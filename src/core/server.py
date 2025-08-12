
import json, datetime as dt
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import redis.asyncio as redis
from src.models import TVWebhook, Trade
from src.utils.config import config
from src.utils.utils import load_json_file, save_json_file, now_iso

app = FastAPI()
rds = None

# 挂载静态文件
app.mount("/static", StaticFiles(directory="src/core/static"), name="static")

def apply_trade(state: dict, t: dict):
    """应用交易到持仓状态"""
    action = t["action"].upper()
    ticker = t["ticker"].upper()
    qty = float(t["qty"])
    price = float(t["price"])
    
    pos = state["positions"].get(ticker, {"qty": 0.0, "avg_cost": 0.0})
    
    if action == "BUY":
        new_qty = pos["qty"] + qty
        if new_qty <= 0:
            new_qty = 0.0
        new_cost = ((pos["qty"]*pos["avg_cost"]) + qty*price) / new_qty if new_qty>0 else 0.0
        pos = {"qty": new_qty, "avg_cost": new_cost}
    elif action == "SELL":
        new_qty = max(0.0, pos["qty"] - qty)
        pos["qty"] = new_qty
        if new_qty == 0:
            pos["avg_cost"] = 0.0
    elif action == "ADJUST":
        pos = {"qty": qty, "avg_cost": price}
    else:
        raise ValueError("action 必须为 BUY/SELL/ADJUST")
    
    state["positions"][ticker] = pos
    rec = {**t}
    if not rec.get("ts"):
        rec["ts"] = now_iso()
    state["trades"].append(rec)
    return state

@app.on_event("startup")
async def _startup():
    """启动时初始化Redis连接"""
    global rds
    rds = await redis.from_url(config.REDIS_URL, decode_responses=True)

@app.get("/health")
async def health():
    """健康检查"""
    return {"ok": True}

@app.get("/holdings")
async def get_holdings():
    """获取持仓信息"""
    return load_json_file(config.HOLDINGS_FILE, {"positions": {}, "trades": []})

@app.post("/holdings/trade")
async def post_trade(trade: Trade):
    """执行交易"""
    state = load_json_file(config.HOLDINGS_FILE, {"positions": {}, "trades": []})
    try:
        state = apply_trade(state, trade.model_dump())
        save_json_file(config.HOLDINGS_FILE, state)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True, "state": state}

class HoldingsSnapshot(BaseModel):
    positions: dict

@app.post("/holdings/set")
async def set_holdings(snapshot: HoldingsSnapshot):
    """设置持仓快照"""
    state = load_json_file(config.HOLDINGS_FILE, {"positions": {}, "trades": []})
    state["positions"] = {
        k.upper(): {
            "qty": float(v.get("qty", 0)),
            "avg_cost": float(v.get("avg_cost", 0))
        }
        for k, v in snapshot.positions.items()
    }
    save_json_file(config.HOLDINGS_FILE, state)
    return {"ok": True, "state": state}

@app.post("/webhook/tradingview")
async def tradingview(req: Request):
    """TradingView Webhook接收"""
    data = await req.json()
    evt = TVWebhook(**data).model_dump()
    key = f"evt:{evt['ticker']}:{hash(json.dumps(evt, sort_keys=True))}"
    
    if await rds.setnx(key, "1"):
        await rds.expire(key, 600)
        await rds.lpush("event_queue", json.dumps({"type": "webhook", "data": evt}))
    
    return {"ok": True}

@app.get("/", response_class=HTMLResponse)
async def get_trade_page():
    """获取交易输入页面"""
    try:
        with open("src/core/templates/trade_input.html", "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>页面文件未找到</h1>", status_code=404)

class TradeParseRequest(BaseModel):
    text: str

class TradeParseResponse(BaseModel):
    success: bool
    trade: dict = None
    analysis: str = None
    error: str = None

@app.post("/api/parse-trade", response_model=TradeParseResponse)
async def parse_trade_natural_language(request: TradeParseRequest):
    """解析自然语言交易描述"""
    try:
        # 使用简单的规则解析，也可以集成大模型
        trade_info = parse_trade_text(request.text)
        
        if not trade_info:
            return TradeParseResponse(
                success=False,
                error="无法解析交易信息，请检查输入格式"
            )
        
        # 执行交易
        state = load_json_file(config.HOLDINGS_FILE, {"positions": {}, "trades": []})
        state = apply_trade(state, trade_info)
        save_json_file(config.HOLDINGS_FILE, state)
        
        return TradeParseResponse(
            success=True,
            trade=trade_info,
            analysis=f"成功解析：{request.text}"
        )
        
    except Exception as e:
        return TradeParseResponse(
            success=False,
            error=f"处理失败: {str(e)}"
        )

def parse_trade_text(text: str) -> dict:
    """解析自然语言交易文本"""
    text = text.lower().strip()
    
    # 简单的关键词匹配解析
    action = None
    if any(word in text for word in ['买', '买入', 'buy', 'purchase']):
        action = "BUY"
    elif any(word in text for word in ['卖', '卖出', 'sell', 'sale']):
        action = "SELL"
    
    if not action:
        return None
    
    # 提取数量
    import re
    qty_match = re.search(r'(\d+(?:\.\d+)?)\s*股', text)
    if not qty_match:
        qty_match = re.search(r'(\d+(?:\.\d+)?)', text)
    
    if not qty_match:
        return None
    
    qty = float(qty_match.group(1))
    
    # 提取价格
    price_match = re.search(r'(\d+(?:\.\d+)?)\s*美元', text)
    if not price_match:
        price_match = re.search(r'(\d+(?:\.\d+)?)', text)
    
    if not price_match:
        return None
    
    price = float(price_match.group(1))
    
    # 提取股票代码（简化处理）
    ticker = None
    if '谷歌' in text or 'google' in text:
        ticker = "GOOGL"
    elif '苹果' in text or 'apple' in text:
        ticker = "AAPL"
    elif '特斯拉' in text or 'tesla' in text:
        ticker = "TSLA"
    elif '微软' in text or 'microsoft' in text:
        ticker = "MSFT"
    elif '亚马逊' in text or 'amazon' in text:
        ticker = "AMZN"
    elif '英伟达' in text or 'nvidia' in text:
        ticker = "NVDA"
    else:
        # 尝试提取股票代码模式
        ticker_match = re.search(r'([A-Z]{1,5})', text.upper())
        if ticker_match:
            ticker = ticker_match.group(1)
    
    if not ticker:
        return None
    
    return {
        "action": action,
        "ticker": ticker,
        "qty": qty,
        "price": price,
        "ts": now_iso()
    }
