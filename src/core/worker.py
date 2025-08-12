
# -*- coding: utf-8 -*-
"""worker.py - 事件消费者主进程"""
import asyncio, json, traceback
import redis.asyncio as redis
from src.utils.config import config
from src.trading.event_handlers import (
    handle_trade_email, handle_risk_alert, handle_news_event, 
    handle_general_event, handle_weekly_digest
)

async def handle_event(rds, evt: dict):
    """事件路由分发器"""
    et = evt.get("type")
    
    # 路由到对应的处理器
    if et == "trade_email":
        await handle_trade_email(rds, evt)
    elif et in ("stop_loss", "take_profit"):
        await handle_risk_alert(rds, evt)
    elif et == "news":
        await handle_news_event(rds, evt)
    elif et == "weekly_digest":
        await handle_weekly_digest(rds)
    else:
        await handle_general_event(rds, evt)

async def main():
    """主事件循环"""
    rds = await redis.from_url(config.REDIS_URL, decode_responses=True)
    print("[worker] 启动成功，等待事件...")
    
    while True:
        item = await rds.brpop("event_queue", timeout=5)
        if not item:
            continue
        
        _, raw = item
        try:
            evt = json.loads(raw)
        except Exception:
            print("[worker] 事件解析失败:", raw)
            continue
        
        try:
            await handle_event(rds, evt)
        except Exception:
            print("[worker] 事件处理失败:\n", traceback.format_exc())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("[worker] 用户停止")
