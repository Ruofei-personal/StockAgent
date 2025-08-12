
# -*- coding: utf-8 -*-
"""poller.py - 轮询监控主进程"""
import asyncio
import redis.asyncio as redis
from src.utils.config import config
from src.monitoring.price_monitor import poll_prices
from src.monitoring.news_monitor import poll_rss, poll_market_pulse, poll_weekly_digest, poll_imap

async def main():
    """主轮询循环"""
    rds = await redis.from_url(config.REDIS_URL, decode_responses=True)
    print("[poller] 启动成功，开始监控...")
    
    # 启动所有监控任务
    tasks = [
        poll_prices(rds),
        poll_rss(rds),
        poll_market_pulse(rds),
        poll_weekly_digest(rds)
    ]
    
    if config.IMAP_ENABLE:
        tasks.append(poll_imap(rds))
    
    await asyncio.gather(*tasks)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("[poller] 用户停止")
