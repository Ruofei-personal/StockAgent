# -*- coding: utf-8 -*-
"""事件处理器模块：处理各种类型的事件"""
import json
from typing import Dict
from src.utils.config import config
from src.notification.notifier import send_email, send_aliyun_sms
from src.analysis.analysis import analyze_event
from src.trading.paper_trading import add_paper_trade
from src.utils.utils import load_json_file

async def should_alert(rds, key: str) -> bool:
    """检查是否应该发送提醒（防刷）"""
    k = f"throttle:{key}"
    if await rds.setnx(k, "1"):
        await rds.expire(k, config.THROTTLE_MIN * 60)
        return True
    return False

async def handle_trade_email(rds, evt: Dict):
    """处理交易邮件事件"""
    subj = f"[Agent] 交易指令已接收 {evt.get('trade')}"
    body = json.dumps(evt, ensure_ascii=False, indent=2)
    send_email(subj, body) or send_aliyun_sms(subj)

async def handle_risk_alert(rds, evt: Dict):
    """处理风险提醒事件（止损/止盈）"""
    tkr = evt.get("ticker")
    pct = evt.get("pct")
    event_type = "止损" if evt.get("type") == "stop_loss" else "止盈"
    subj = f"[Agent] {event_type} {tkr} {pct:+.2%}"
    body = json.dumps(evt, ensure_ascii=False, indent=2)
    send_email(subj, body) or send_aliyun_sms(subj)

async def handle_news_event(rds, evt: Dict):
    """处理新闻事件"""
    from src.analysis.llm_client import analyze_sentiment
    
    text = (evt.get("title", "") + " " + evt.get("summary", "")).strip()
    if text:
        try:
            s = analyze_sentiment(text)
            val = 1.0 if s.get("label") == "positive" else (-1.0 if s.get("label") == "negative" else 0.0)
            await rds.lpush("sent:all", str(val))
            await rds.ltrim("sent:all", 0, 499)
            evt["sentiment"] = s
        except Exception:
            evt["sentiment"] = {"label": "neutral", "score": 0.5}

async def handle_general_event(rds, evt: Dict):
    """处理一般事件"""
    key = evt.get("ticker") or evt.get("type")
    if not await should_alert(rds, key):
        return
    
    # 分析事件
    analysis, buy_lines, dr_text = await analyze_event(evt, rds)
    
    # 添加纸面交易记录
    for line in buy_lines:
        if "BUY候选" in line:
            parts = line.split()
            ticker = parts[1]
            score = float(parts[2].split("=")[1])
            price = float(parts[3].split("=")[1])
            add_paper_trade(ticker, price, score, evt.get("type"))
    
    # 发送通知
    subject = f"[Agent] {evt.get('type')} 触发"
    body = (
        f"事件:\n{json.dumps(evt, ensure_ascii=False, indent=2)}\n\n"
        f"快评:\n{analysis}\n\n"
        f"Undervaluation候选:\n" + ("\n".join(buy_lines) or "无") + dr_text
    )
    
    ok = send_email(subject, body)
    if not ok:
        send_aliyun_sms(subject + " " + (" ".join(buy_lines))[:300])

async def handle_weekly_digest(rds):
    """处理周度汇总事件"""
    from src.trading.paper_trading import backfill_paper_trades, summarize_trades
    
    try:
        backfill_paper_trades()
        items = await rds.lrange("digest:cands", 0, 99)
        header = "本周买入候选：\n" + ("\n".join(reversed(items)) if items else "（无）")
        stats = "\n\n回放统计：\n" + summarize_trades()
        ok = send_email("[Agent] 每周买入候选汇总", header + stats)
        if ok and items:
            await rds.delete("digest:cands")
    except Exception as e:
        print("[worker] weekly digest error:", e)

def load_holdings():
    """加载持仓数据"""
    return load_json_file(config.HOLDINGS_FILE, {"positions": {}, "trades": []})
