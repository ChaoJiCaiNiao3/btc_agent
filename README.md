# BTC Low-Vol Direction Agent

可对话的 BTC 低波突破方向量化分析 Agent。

用户通过 HTTP 与 Agent 多轮对话，Agent 自主调用多交易所数据工具（Binance / Deribit / CoinGecko），基于 ReAct loop 输出带证据链的方向概率报告。

## 技术栈

- **FastAPI** — HTTP 框架，SSE 流式响应
- **Anthropic SDK** — claude-sonnet-4-6，原生 tool use + streaming
- **httpx** — 异步 HTTP 客户端，对接 4 个数据源
- **Pydantic v2** — 请求/响应校验

## 快速启动

```bash
cp .env.example .env
# 填入 ANTHROPIC_API_KEY

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

API 文档：http://localhost:8000/docs

## API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/chat` | 发送消息，SSE 流式返回 |
| GET  | `/chat/sessions/{id}` | 获取会话历史 |
| DELETE | `/chat/sessions/{id}` | 删除会话 |
| GET  | `/chat/sessions` | 列出所有会话 |
| GET  | `/health` | 服务健康检查 |

## 使用示例

```bash
curl -N -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "BTC 4H 布林带收口，现在低波，帮我判断方向"}'
```

SSE 响应流：
```
data: {"type": "session", "session_id": "abc-123"}
data: {"type": "text", "content": "正在获取衍生品数据..."}
data: {"type": "tool_call", "name": "get_derivatives_metrics", "status": "calling"}
data: {"type": "tool_call", "name": "get_derivatives_metrics", "status": "done"}
data: {"type": "text", "content": "基于当前数据分析如下..."}
data: {"type": "done"}
```

多轮对话：
```bash
curl -N -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "abc-123", "message": "如果做多，止损放哪合适？"}'
```

## 数据工具

| 工具 | 数据源 | 内容 |
|------|--------|------|
| `get_derivatives_metrics` | Binance FAPI | 资金费率、OI、多空比、Taker 比 |
| `get_orderbook_liquidity` | Binance SPOT | 盘口深度、买卖价 |
| `get_option_sentiment` | Deribit | 期权 IV、PCR 原始数据 |
| `get_sentiment_risk_proxies` | CoinGecko + Alt.me | FNG 指数、BTC 市值占比、USDT 流量 |

## 架构说明

```
POST /chat
  └── chat router (FastAPI)
        └── agent loop (ReAct)
              ├── Anthropic claude-sonnet-4-6 (streaming)
              └── tool dispatcher
                    ├── binance.py   (async httpx)
                    ├── deribit.py   (async httpx)
                    └── sentiment.py (async httpx)
```

Agent loop 核心：Claude 返回 `tool_use` → 执行工具 → 结果追加历史 → 继续推理，直到 `end_turn`。
