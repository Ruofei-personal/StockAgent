# -*- coding: utf-8 -*-
"""分析模块：AI分析、估值评分、买入候选选择"""
import pandas as pd
import numpy as np
import yfinance as yf
from typing import Dict, List, Tuple
from src.utils.config import config
from src.analysis.llm_client import quick_judge, analyze_sentiment, deep_research_ticker

def _rank_series(s: pd.Series, reverse=False):
    """计算百分位排名"""
    r = s.rank(pct=True, na_option="keep")
    if reverse:
        r = 1.0 - r
    return r.fillna(r.min() if r.notna().any() else 0.0)

def _sma(series: pd.Series, win: int):
    """计算简单移动平均"""
    return series.rolling(window=win, min_periods=win).mean()

def compute_undervaluation_scores(tickers: List[str]) -> pd.DataFrame:
    """计算股票估值评分"""
    if not tickers:
        return pd.DataFrame()
    
    # 下载价格数据
    px = yf.download(tickers, period="1y", interval="1d", progress=False)["Adj Close"].ffill()
    if isinstance(px, pd.Series):
        px = px.to_frame()
    
    last = px.iloc[-1]
    hi52 = px.rolling(252, min_periods=20).max().iloc[-1]
    dd52 = 1.0 - (last / hi52)
    mom20 = (last / px.iloc[-21]) - 1.0 if len(px) > 21 else pd.Series(index=last.index, dtype=float)
    sma50 = _sma(px, 50).iloc[-1]

    # 获取基本面数据
    pe = {}; ps = {}; ev_rev = {}
    for t in last.index:
        try:
            info = yf.Ticker(t).info or {}
            pe[t] = info.get("forwardPE") or info.get("trailingPE") or np.nan
            ps[t] = info.get("priceToSalesTrailing12Months") or np.nan
            ev_rev[t] = info.get("enterpriseToRevenue") or np.nan
        except Exception:
            pe[t] = ps[t] = ev_rev[t] = np.nan
    
    pe = pd.Series(pe); ps = pd.Series(ps); ev_rev = pd.Series(ev_rev)

    # 计算评分
    dd52_s = _rank_series(dd52, reverse=False)
    pe_s = _rank_series(pe, reverse=True)
    ps_s = _rank_series(ps, reverse=True)
    ev_s = _rank_series(ev_rev, reverse=True)
    score = 0.35*dd52_s + 0.25*pe_s + 0.25*ps_s + 0.15*ev_s

    out = pd.DataFrame({
        "price": last, "dd52w": dd52, "pe": pe, "ps": ps, "ev_rev": ev_rev,
        "mom20": mom20, "sma50": sma50, "score": score,
    })
    return out.sort_values("score", ascending=False)

def pick_buy_candidates(scores: pd.DataFrame, held: set, eff_thresh: float) -> pd.DataFrame:
    """选择买入候选"""
    if scores.empty:
        return scores.head(0)
    
    # 过滤条件
    filt = scores[scores["mom20"].fillna(-1) >= config.MIN_MOMENTUM_20D]
    
    if config.REQUIRE_PRICE_ABOVE_SMA50:
        filt = filt[filt["price"] >= filt["sma50"].fillna(1e9)]
    
    # 排除已持仓
    filt = filt[~filt.index.isin({s.upper() for s in held})]
    
    return filt[filt["score"] >= eff_thresh].head(config.MAX_BUY_N)

async def get_sentiment_adjustment(rds) -> Tuple[float, float]:
    """获取情绪调节值"""
    vals = [float(x) for x in (await rds.lrange("sent:all", 0, 99))]
    avg = sum(vals)/len(vals) if vals else 0.0
    adj = (-0.02 if avg > 0.2 else (0.02 if avg < -0.2 else 0.0))
    return adj, avg

async def analyze_event(evt: Dict, rds) -> Tuple[str, List[str], str]:
    """分析事件并生成买入候选"""
    # 快速点评
    try:
        analysis = quick_judge(evt)
    except Exception as e:
        analysis = f"[quick_judge失败] {e}"

    # 计算买入候选
    buy_lines = []
    try:
        state = load_holdings()
        held = {k for k, v in state.get("positions", {}).items() if v.get("qty", 0) > 0}
        scores = compute_undervaluation_scores(config.TICKERS)
        adj, sent_avg = await get_sentiment_adjustment(rds)
        eff_thresh = max(0.0, min(0.95, config.BUY_SCORE_MIN + adj))
        cands_df = pick_buy_candidates(scores, held, eff_thresh)
        
        for tkr, row in cands_df.iterrows():
            buy_lines.append(
                f"BUY候选 {tkr}: 分数={row['score']:.2f} 价={row['price']:.2f} "
                f"dd52={row['dd52w']:.2%} mom20={row['mom20']:.2%}"
            )
            await rds.lpush("digest:cands", buy_lines[-1])
    except Exception as e:
        buy_lines = [f"[advisor失败] {e}"]

    # Deep Research
    dr_text = ""
    do_deep = (config.DEEPSEARCH_MODE == "always") or (
        config.DEEPSEARCH_MODE == "auto" and buy_lines and "BUY候选" in "\n".join(buy_lines)
    )
    
    if do_deep and buy_lines:
        first_tkr = buy_lines[0].split()[1]
        try:
            dr_text = "\n[DeepResearch]\n" + deep_research_ticker(first_tkr)
        except Exception as e:
            dr_text = f"\n[DeepResearch失败] {e}"

    return analysis, buy_lines, dr_text

def load_holdings():
    """加载持仓数据"""
    from src.utils.utils import load_json_file
    return load_json_file(config.HOLDINGS_FILE, {"positions": {}, "trades": []})
