# -*- coding: utf-8 -*-
"""价格监控模块：价格波动监控、止损止盈检查"""
import asyncio, time, traceback
import pandas as pd
import yfinance as yf
from src.utils.config import config
from src.utils.utils import load_json_file
import json

async def push(rds, evt):
    """推送事件到Redis队列"""
    await rds.lpush("event_queue", json.dumps(evt, ensure_ascii=False))

async def poll_prices(rds):
    """价格监控主循环"""
    bars = max(1, config.PRICE_LOOKBACK_MIN // 5)
    
    while True:
        try:
            # 下载价格数据
            data = yf.download(
                config.TICKERS, 
                period="2d", 
                interval="5m", 
                progress=False
            )["Close"].ffill()
            
            if isinstance(data, pd.Series):
                data = data.to_frame()
            
            last = data.tail(bars + 1)
            if len(last) < bars + 1:
                await asyncio.sleep(config.POLL_INTERVAL_SEC)
                continue
            
            # 计算价格变化
            ret = (last.iloc[-1] / last.iloc[0] - 1.0) * 100
            
            # 检查价格波动
            for tkr, pct in ret.items():
                try:
                    pct = float(pct)
                    if abs(pct) >= config.MOVE_PCT_THRESHOLD:
                        evt = {
                            "type": "price_spike",
                            "ticker": tkr,
                            "pct_30m": pct,
                            "lookback_min": config.PRICE_LOOKBACK_MIN,
                            "source": "yfinance"
                        }
                        bucket = int(time.time() // 3600)
                        await rds.incr(f"stats:spike:{bucket}")
                        await rds.expire(f"stats:spike:{bucket}", 3*3600)
                        await push(rds, evt)
                except Exception:
                    print("[poller] 价格循环错误:\n", traceback.format_exc())
            
            # 止损/止盈检查
            await check_risk_alerts(rds, last.iloc[-1])
            
        except Exception:
            print("[poller] 价格监控错误:\n", traceback.format_exc())
        
        await asyncio.sleep(config.POLL_INTERVAL_SEC)

async def check_risk_alerts(rds, latest_prices):
    """检查止损止盈触发"""
    try:
        state = load_holdings()
        positions = state.get("positions", {})
        
        for tkr, pos in positions.items():
            qty = float(pos.get("qty", 0.0))
            avg = float(pos.get("avg_cost", 0.0))
            
            if qty <= 0 or avg <= 0:
                continue
            
            if tkr not in latest_prices.index:
                continue
            
            cur = float(latest_prices[tkr])
            
            # 止损检查
            if cur <= avg * (1.0 - config.STOP_LOSS_PCT):
                key = f"risk:sl:{tkr}"
                if await rds.setnx(key, "1"):
                    await rds.expire(key, config.RISK_ALERT_COOLDOWN_HR * 3600)
                    await push(rds, {
                        "type": "stop_loss",
                        "ticker": tkr,
                        "price": cur,
                        "avg_cost": avg,
                        "pct": cur/avg - 1.0
                    })
            
            # 止盈检查
            if cur >= avg * (1.0 + config.TAKE_PROFIT_PCT):
                key = f"risk:tp:{tkr}"
                if await rds.setnx(key, "1"):
                    await rds.expire(key, config.RISK_ALERT_COOLDOWN_HR * 3600)
                    await push(rds, {
                        "type": "take_profit",
                        "ticker": tkr,
                        "price": cur,
                        "avg_cost": avg,
                        "pct": cur/avg - 1.0
                    })
                    
    except Exception:
        print("[poller] 风险检查错误:\n", traceback.format_exc())

def load_holdings():
    """加载持仓数据"""
    return load_json_file(config.HOLDINGS_FILE, {"positions": {}, "trades": []})
