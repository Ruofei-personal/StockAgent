
# -*- coding: utf-8 -*-
"""与 OpenAI 模型交互：
- quick_judge: 事件快速点评
- analyze_sentiment: 新闻情绪分析
- deep_research_ticker: 对单只股票做近30天深度研究（带引用）
"""
import os, json
from openai import OpenAI
from src.utils.config import config

def client():
    """创建OpenAI客户端"""
    proj = os.getenv("OPENAI_PROJECT_ID")
    return OpenAI(project=proj) if proj else OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def quick_judge(payload: dict) -> str:
    """快速点评事件"""
    c = client()
    r = c.chat.completions.create(
        model=config.LLM_MODEL,
        temperature=0.2,
        messages=[
            {"role": "system", "content": "你是严谨的美股分析师与风控官。输出中文短句要点。"},
            {"role": "user", "content": f"对以下事件做判断：是否需要买入/减仓/止损/旁观？给出置信度(0-1)与最多3条理由。事件: {payload}"}
        ]
    )
    return r.choices[0].message.content.strip()

def analyze_sentiment(text: str) -> dict:
    """分析新闻情绪"""
    c = client()
    prompt = (
        "请判断以下新闻对相关股票整体情绪：只返回JSON，字段"
        "label∈{positive,neutral,negative}, score∈[0,1]。新闻：\n" + (text or "")
    )
    r = c.chat.completions.create(
        model=config.SENTIMENT_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": "你是严格的金融情绪分类器。"},
            {"role": "user", "content": prompt}
        ]
    )
    try:
        return json.loads(r.choices[0].message.content.strip())
    except Exception:
        return {"label": "neutral", "score": 0.5}

def deep_research_ticker(ticker: str) -> str:
    """用 Deep Research API 检索近30天与该股票的关键发展，返回带引用的中文要点。"""
    if not config.DEEPSEARCH:
        return ""
    
    c = client()
    system_message = (
        "你是一位资深金融研究员，需梳理近30天该美股的关键动态。"
        "重点：财报/指引、并购/合作、监管/诉讼、重大订单/产能、产品发布、分析师评级变化、竞争格局。"
        "请用中文分点输出，并在关键数字后附引用。"
    )
    user_query = f"Research the last 30 days of material developments for {ticker} (US equity). Include citations."
    
    resp = c.responses.create(
        model=config.DR_MODEL,
        input=[
            {"role": "developer", "content": [{"type": "input_text", "text": system_message}]},
            {"role": "user", "content": [{"type": "input_text", "text": user_query}]}
        ],
        reasoning={"summary": "auto"},
        tools=[{"type": "web_search_preview"}]
    )
    
    try:
        text = resp.output[-1].content[0].text
    except Exception:
        return "【DeepResearch返回解析失败】"
    
    try:
        anns = getattr(resp.output[-1].content[0], "annotations", None) or []
        cites = []
        for a in anns:
            title = getattr(a, "title", "source")
            url = getattr(a, "url", "")
            cites.append(f"- {title}: {url}")
        
        if cites:
            text += "\n\n参考来源：\n" + "\n".join(list(dict.fromkeys(cites))[:10])
    except Exception:
        pass
    
    return text
