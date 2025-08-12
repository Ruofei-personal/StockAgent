# -*- coding: utf-8 -*-
"""配置管理模块"""
import os
from typing import List
from dotenv import load_dotenv

# 自动加载 .env 文件
load_dotenv()

class Config:
    """集中管理所有配置项"""
    
    # Redis配置
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # API配置
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", "8080"))
    
    # 文件路径配置
    HOLDINGS_FILE = os.getenv("HOLDINGS_FILE", "./data/holdings.json")
    TRADES_FILE = os.getenv("TRADES_FILE", "./data/trades.json")
    
    # 轮询配置
    POLL_INTERVAL_SEC = int(os.getenv("POLL_INTERVAL_SEC", "300"))
    MARKET_PULSE_INTERVAL_SEC = int(os.getenv("MARKET_PULSE_INTERVAL_SEC", "3600"))
    DIGEST_ENABLE = os.getenv("DIGEST_ENABLE", "true").lower() == "true"
    DIGEST_INTERVAL_SEC = int(os.getenv("DIGEST_INTERVAL_SEC", "604800"))
    
    # 价格监控配置
    TICKERS = [x.strip().upper() for x in os.getenv("TICKERS", "NVDA,MSFT").split(",") if x.strip()]
    MOVE_PCT_THRESHOLD = float(os.getenv("MOVE_PCT_THRESHOLD", "3.0"))
    PRICE_LOOKBACK_MIN = int(os.getenv("PRICE_LOOKBACK_MIN", "30"))
    
    # 风险控制配置
    STOP_LOSS_PCT = float(os.getenv("STOP_LOSS_PCT", "0.07"))
    TAKE_PROFIT_PCT = float(os.getenv("TAKE_PROFIT_PCT", "0.15"))
    RISK_ALERT_COOLDOWN_HR = int(os.getenv("RISK_ALERT_COOLDOWN_HR", "12"))
    
    # 新闻配置
    NEWS_RSS = [x.strip() for x in os.getenv("NEWS_RSS", "").split("|") if x.strip()]
    NEWS_KEYWORDS = [x.strip().lower() for x in os.getenv("NEWS_KEYWORDS", "").split(",") if x.strip()]
    
    # IMAP配置
    IMAP_ENABLE = os.getenv("IMAP_ENABLE", "false").lower() == "true"
    IMAP_HOST = os.getenv("IMAP_HOST", "")
    IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))
    IMAP_SSL = os.getenv("IMAP_SSL", "true").lower() == "true"
    IMAP_USER = os.getenv("IMAP_USER", "")
    IMAP_PASS = os.getenv("IMAP_PASS", "")
    IMAP_FOLDER = os.getenv("IMAP_FOLDER", "INBOX")
    IMAP_SUBJ_PREFIX = os.getenv("IMAP_TRADE_SUBJECT_PREFIX", "TRADE:")
    IMAP_POLL_SEC = int(os.getenv("IMAP_POLL_SEC", "60"))
    
    # Worker配置
    THROTTLE_MIN = int(os.getenv("THROTTLE_MIN", "45"))
    DEEPSEARCH_MODE = os.getenv("DEEPSEARCH_MODE", "auto").lower()
    BUY_SCORE_MIN = float(os.getenv("BUY_SCORE_MIN", "0.70"))
    MAX_BUY_N = int(os.getenv("MAX_BUY_N", "3"))
    MIN_MOMENTUM_20D = float(os.getenv("MIN_MOMENTUM_20D", "0.0"))
    REQUIRE_PRICE_ABOVE_SMA50 = os.getenv("REQUIRE_PRICE_ABOVE_SMA50", "false").lower() == "true"
    
    # LLM配置
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-5")
    DEEPSEARCH = os.getenv("DEEPSEARCH", "true").lower() == "true"
    DR_MODEL = os.getenv("DEEPRESEARCH_MODEL", "o4-mini-deep-research-2025-06-26")
    SENTIMENT_MODEL = os.getenv("SENTIMENT_MODEL") or LLM_MODEL
    
    # 通知配置
    SMTP_HOST = os.getenv("SMTP_HOST")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASS = os.getenv("SMTP_PASS")
    EMAIL_FROM = os.getenv("EMAIL_FROM") or SMTP_USER
    EMAIL_TO = [x.strip() for x in os.getenv("EMAIL_TO", "").split(",") if x.strip()]
    
    ALIYUN_ACCESS_KEY_ID = os.getenv("ALIYUN_ACCESS_KEY_ID")
    ALIYUN_ACCESS_KEY_SECRET = os.getenv("ALIYUN_ACCESS_KEY_SECRET")
    ALIYUN_SMS_SIGN_NAME = os.getenv("ALIYUN_SMS_SIGN_NAME")
    ALIYUN_SMS_TEMPLATE_CODE = os.getenv("ALIYUN_SMS_TEMPLATE_CODE")
    ALIYUN_SMS_PHONE_NUMBERS = [x.strip() for x in os.getenv("ALIYUN_SMS_PHONE_NUMBERS", "").split(",") if x.strip()]

# 全局配置实例
config = Config()
