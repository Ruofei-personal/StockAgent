
from pydantic import BaseModel, Field
from typing import Optional

class TVWebhook(BaseModel):
    """TradingView Webhook 入参"""
    ticker: str
    event: str
    price: Optional[float] = None
    note: Optional[str] = None

class Trade(BaseModel):
    """持仓交易指令"""
    action: str = Field(..., description="BUY/SELL/ADJUST")
    ticker: str
    qty: float
    price: float
    ts: Optional[str] = Field(None, description="ISO时间，留空则由服务端补齐")
