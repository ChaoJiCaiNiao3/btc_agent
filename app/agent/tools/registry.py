from __future__ import annotations

import json
from typing import Any

from app.agent.tools.binance import get_derivatives_metrics, get_orderbook_liquidity
from app.agent.tools.deribit import get_option_sentiment
from app.agent.tools.sentiment import get_sentiment_risk_proxies

# ── Anthropic tool definitions (JSON Schema) ──────────────────────────────────

TOOLS: list[dict] = [
    {
        "name": "get_derivatives_metrics",
        "description": (
            "获取 Binance 合约端原始数据，包含：资金费率（funding rate）、"
            "未平仓合约量（OI）及历史、全局多空账户比、Taker 多空比。"
            "适合判断拥挤度与主动方向。"
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "交易对，如 BTCUSDT",
                    "default": "BTCUSDT",
                },
                "period": {
                    "type": "string",
                    "description": "历史数据粒度",
                    "enum": ["5m", "15m", "30m", "1h", "4h"],
                    "default": "5m",
                },
                "limit": {
                    "type": "integer",
                    "description": "历史条数，默认 30",
                    "default": 30,
                },
            },
        },
    },
    {
        "name": "get_orderbook_liquidity",
        "description": (
            "获取 Binance 现货盘口原始数据，包含：前 N 档买卖深度（bids/asks）、"
            "最优买卖价（book ticker）。适合判断盘口失衡与微观流动性。"
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {
                    "type": "string",
                    "description": "交易对，如 BTCUSDT",
                    "default": "BTCUSDT",
                },
                "limit": {
                    "type": "integer",
                    "description": "盘口深度档数，默认 100",
                    "default": 100,
                },
            },
        },
    },
    {
        "name": "get_option_sentiment",
        "description": (
            "获取 Deribit 期权原始数据（已过滤：DTE 7-45天、近ATM ±15%、OI≥10）。"
            "包含 mark_iv、bid/ask、open_interest 等字段，适合计算 PCR 与 IV skew。"
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "currency": {
                    "type": "string",
                    "description": "标的币种",
                    "enum": ["BTC", "ETH"],
                    "default": "BTC",
                },
            },
        },
    },
    {
        "name": "get_sentiment_risk_proxies",
        "description": (
            "获取宏观情绪与风险偏好原始数据：Fear & Greed 指数（近7天）、"
            "CoinGecko 全市场数据（BTC 市值占比）、USDT/USDC 近30日市值流量。"
            "适合判断场外资金进出背景。"
        ),
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
]

# ── Tool dispatcher ───────────────────────────────────────────────────────────

_DISPATCH: dict[str, Any] = {
    "get_derivatives_metrics": get_derivatives_metrics,
    "get_orderbook_liquidity": get_orderbook_liquidity,
    "get_option_sentiment": get_option_sentiment,
    "get_sentiment_risk_proxies": get_sentiment_risk_proxies,
}


async def dispatch(name: str, inputs: dict) -> str:
    """调用对应工具函数，返回 JSON 字符串（供 Anthropic tool_result 使用）。"""
    fn = _DISPATCH.get(name)
    if fn is None:
        return json.dumps({"ok": False, "error": f"unknown tool: {name}"})
    result = await fn(**inputs)
    return json.dumps(result, ensure_ascii=False)
