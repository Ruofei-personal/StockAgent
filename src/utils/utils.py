# -*- coding: utf-8 -*-
"""通用工具函数模块"""
import os, json, datetime as dt, pathlib
from typing import Dict, Any

def ensure_dirs(file_path: str):
    """确保文件所在目录存在"""
    pathlib.Path(file_path).parent.mkdir(parents=True, exist_ok=True)

def now_iso() -> str:
    """获取当前时间的ISO格式字符串"""
    return dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def load_json_file(file_path: str, default_value: Any = None) -> Any:
    """加载JSON文件，失败时返回默认值"""
    ensure_dirs(file_path)
    p = pathlib.Path(file_path)
    if not p.exists():
        return default_value
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default_value

def save_json_file(file_path: str, data: Any):
    """保存数据到JSON文件"""
    ensure_dirs(file_path)
    pathlib.Path(file_path).write_text(
        json.dumps(data, ensure_ascii=False, indent=2), 
        encoding="utf-8"
    )

def parse_trade_subject(subject: str, prefix: str) -> Dict[str, Any]:
    """解析交易邮件主题"""
    try:
        s = (subject or "").strip()
        if not s.upper().startswith(prefix.upper()):
            return None
        s = s[len(prefix):].strip()
        parts = s.split()
        if len(parts) < 5:
            return None
        action = parts[0].upper()
        ticker = parts[1].upper()
        qty = float(parts[2])
        if parts[3] != "@":
            return None
        price = float(parts[4])
        return {"action": action, "ticker": ticker, "qty": qty, "price": price}
    except Exception:
        return None
