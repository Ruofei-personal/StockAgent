# -*- coding: utf-8 -*-
"""新闻监控模块：RSS监控、邮件监控、市场脉搏"""
import asyncio, time, traceback, imaplib, email
import feedparser
from src.utils.config import config
from src.utils.utils import parse_trade_subject
import json

async def push(rds, evt):
    """推送事件到Redis队列"""
    await rds.lpush("event_queue", json.dumps(evt, ensure_ascii=False))

async def poll_rss(rds):
    """RSS新闻监控"""
    seen_key = "seen:rss"
    
    while True:
        try:
            if not config.NEWS_RSS:
                await asyncio.sleep(config.POLL_INTERVAL_SEC)
                continue
            
            for url in config.NEWS_RSS:
                d = feedparser.parse(url)
                entries = getattr(d, "entries", []) or []
                
                for e in entries[:30]:
                    uid = e.get("id") or e.get("link") or f"{url}:{e.get('title','')[:60]}:{e.get('published','')}"
                    added = await rds.sadd(seen_key, uid)
                    await rds.expire(seen_key, 7*24*3600)
                    
                    if not added:
                        continue
                    
                    title = (e.get("title") or "").strip()
                    summary = (e.get("summary") or "").strip()
                    text_lc = (title + " " + summary).lower()
                    
                    if config.NEWS_KEYWORDS and not any(k in text_lc for k in config.NEWS_KEYWORDS):
                        continue
                    
                    bucket = int(time.time() // 3600)
                    await rds.incr(f"stats:news:{bucket}")
                    await rds.expire(f"stats:news:{bucket}", 3*3600)
                    
                    evt = {
                        "type": "news",
                        "title": title,
                        "summary": summary,
                        "link": e.get("link"),
                        "published": e.get("published", ""),
                        "source": url
                    }
                    await push(rds, evt)
                    
        except Exception:
            print("[poller] RSS错误:\n", traceback.format_exc())
        
        await asyncio.sleep(config.POLL_INTERVAL_SEC)

async def poll_market_pulse(rds):
    """市场脉搏监控"""
    while True:
        try:
            bucket = int(time.time() // 3600)
            spikes = int(await rds.get(f"stats:spike:{bucket}") or 0)
            news = int(await rds.get(f"stats:news:{bucket}") or 0)
            
            evt = {
                "type": "market_pulse",
                "data": {
                    "scope": "market",
                    "want_deepsearch": "auto",
                    "stats": {
                        "spikes_last_hour": spikes,
                        "news_last_hour": news
                    }
                }
            }
            await push(rds, evt)
            
        except Exception:
            print("[poller] 市场脉搏错误:\n", traceback.format_exc())
        
        await asyncio.sleep(config.MARKET_PULSE_INTERVAL_SEC)

async def poll_weekly_digest(rds):
    """周度汇总监控"""
    if not config.DIGEST_ENABLE:
        return
    
    while True:
        try:
            await push(rds, {"type": "weekly_digest"})
        except Exception:
            print("[poller] 周度汇总错误:\n", traceback.format_exc())
        
        await asyncio.sleep(config.DIGEST_INTERVAL_SEC)

async def poll_imap(rds):
    """IMAP邮件监控"""
    if not config.IMAP_ENABLE:
        return
    
    while True:
        try:
            if config.IMAP_SSL:
                M = imaplib.IMAP4_SSL(config.IMAP_HOST, config.IMAP_PORT)
            else:
                M = imaplib.IMAP4(config.IMAP_HOST, config.IMAP_PORT)
            
            M.login(config.IMAP_USER, config.IMAP_PASS)
            M.select(config.IMAP_FOLDER)
            
            typ, data = M.search(None, 'UNSEEN')
            if typ == "OK" and data and data[0]:
                for num in data[0].split():
                    typ2, msg_data = M.fetch(num, '(RFC822)')
                    if typ2 != "OK" or not msg_data:
                        continue
                    
                    msg = email.message_from_bytes(msg_data[0][1])
                    subj = msg.get('Subject', '')
                    parsed = (subj and subj.strip()) and subj or ""
                    
                    t = None
                    if parsed:
                        t = parse_trade_subject(parsed, config.IMAP_SUBJ_PREFIX)
                    
                    if t:
                        await rds.lpush("event_queue", json.dumps({"type": "trade_email", "trade": t}))
                    
                    M.store(num, '+FLAGS', '\\Seen')
            
            M.logout()
            
        except Exception as e:
            print("[poller] IMAP错误:", e)
        
        await asyncio.sleep(config.IMAP_POLL_SEC)
