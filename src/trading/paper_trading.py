# -*- coding: utf-8 -*-
"""纸面交易模块：交易记录、回放统计"""
import pandas as pd
import yfinance as yf
from typing import Dict, List
from src.utils.config import config
from src.utils.utils import load_json_file, save_json_file, now_iso

def add_paper_trade(ticker: str, price: float, score: float, event_type: str, extras: Dict = None):
    """添加纸面交易记录"""
    items = load_trades()
    rec = {
        "ticker": ticker,
        "ts": now_iso(),
        "price": float(price),
        "score": float(score),
        "event": event_type,
        "extras": extras or {},
        "t1": None,
        "t5": None,
        "t20": None
    }
    items.append(rec)
    save_trades(items)

def _find_row_at_offset(hist: pd.Series, anchor_ts: str, offset_days: int) -> float:
    """在历史数据中找到指定偏移天数的价格"""
    idx = hist.index
    anchor = pd.to_datetime(anchor_ts.replace("Z", ""))
    pos = idx.get_indexer([anchor], method="nearest")[0]
    target_pos = min(len(idx) - 1, pos + offset_days)
    return float(hist.iloc[target_pos])

def backfill_paper_trades():
    """回填纸面交易的T+1/T+5/T+20数据"""
    items = load_trades()
    if not items:
        return
    
    tickers = sorted(set(x["ticker"] for x in items))
    hist = yf.download(tickers, period="400d", interval="1d", progress=False)["Adj Close"].ffill()
    
    if isinstance(hist, pd.Series):
        hist = hist.to_frame()
    
    changed = False
    for it in items:
        tkr = it["ticker"]
        if tkr not in hist.columns:
            continue
        
        s = hist[tkr].dropna()
        try:
            if it["t1"] is None:
                it["t1"] = _find_row_at_offset(s, it["ts"], 1) / it["price"] - 1.0
            if it["t5"] is None:
                it["t5"] = _find_row_at_offset(s, it["ts"], 5) / it["price"] - 1.0
            if it["t20"] is None:
                it["t20"] = _find_row_at_offset(s, it["ts"], 20) / it["price"] - 1.0
            changed = True
        except Exception:
            pass
    
    if changed:
        save_trades(items)

def summarize_trades() -> str:
    """汇总交易统计"""
    items = load_trades()
    if not items:
        return "本周没有新增候选。"
    
    df = pd.DataFrame(items)
    line = []
    
    for col, name in [("t1", "T+1"), ("t5", "T+5"), ("t20", "T+20")]:
        if col in df.columns and df[col].notna().any():
            vals = df[col].dropna().astype(float)
            line.append(f"{name} 平均: {vals.mean():.2%} | 中位数: {vals.median():.2%}")
    
    return "\n".join(line) or "样本不足，尚无统计。"

def load_trades() -> List[Dict]:
    """加载交易记录"""
    return load_json_file(config.TRADES_FILE, [])

def save_trades(items: List[Dict]):
    """保存交易记录"""
    save_json_file(config.TRADES_FILE, items)
