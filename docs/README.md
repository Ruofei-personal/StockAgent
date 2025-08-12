
# stock-agent-v3

事件驱动的美股监控 + 决策提醒系统：新闻抓取、价格监控、持仓止损/止盈、AI 情绪分析、估值评分、Deep Research、每周买入候选汇总、纸面回放与错因复盘。

## 🏗️ 项目结构

### 核心模块
- **`server.py`** (100行) - FastAPI服务器，提供REST API
- **`worker.py`** (50行) - 事件消费者主进程
- **`poller.py`** (30行) - 轮询监控主进程

### 功能模块
- **`analysis.py`** (90行) - AI分析、估值评分、买入候选选择
- **`paper_trading.py`** (70行) - 纸面交易记录、回放统计
- **`event_handlers.py`** (80行) - 各种事件类型的处理器
- **`price_monitor.py`** (90行) - 价格监控、止损止盈检查
- **`news_monitor.py`** (120行) - RSS监控、邮件监控、市场脉搏

### 支持模块
- **`config.py`** (70行) - 集中配置管理
- **`utils.py`** (50行) - 通用工具函数
- **`llm_client.py`** (80行) - OpenAI API客户端
- **`notifier.py`** (70行) - 邮件和短信通知
- **`models.py`** (19行) - 数据模型定义

## 🚀 快速开始
```bash
cp .env.example .env
# 编辑 .env：填 OPENAI_API_KEY、SMTP 等
docker compose up -d --build
docker compose logs -f api poller worker
```

## 📡 API接口
- `GET /health` - 健康检查
- `GET /holdings` - 获取持仓信息
- `POST /holdings/trade` - 执行交易
- `POST /holdings/set` - 设置持仓快照
- `POST /webhook/tradingview` - TradingView Webhook

## 🔄 事件类型
- **price_spike** - 价格波动
- **news** - 新闻事件
- **stop_loss** - 止损触发
- **take_profit** - 止盈触发
- **market_pulse** - 市场脉搏
- **weekly_digest** - 周度汇总
- **trade_email** - 邮件交易指令

## 📊 数据文件
- `./data/holdings.json` - 持仓数据
- `./data/trades.json` - 交易记录

## ✨ 重构亮点
- **模块化设计**：将大文件拆分为专注的小模块
- **配置集中化**：统一管理所有环境变量
- **代码复用**：通用功能提取到工具模块
- **职责分离**：每个模块只负责特定功能
- **易于维护**：代码结构清晰，便于扩展

> 生成时间：2025-08-12T22:27:35.574172Z
