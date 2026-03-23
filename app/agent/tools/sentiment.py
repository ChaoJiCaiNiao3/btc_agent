from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any

import httpx

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
USER_AGENT = "btc-agent/1.0"
DEFAULT_TIMEOUT = 12.0

_CG_KEY = os.getenv("COINGECKO_API_KEY")
_CG_KEY_HEADER = os.getenv("COINGECKO_API_KEY_HEADER", "x-cg-demo-api-key")


def _now() -> str:
    return datetime.now(UTC).isoformat()


async def _cg_get(url: str, params: dict | None = None) -> Any:
    headers = {"User-Agent": USER_AGENT}
    if _CG_KEY:
        headers[_CG_KEY_HEADER] = _CG_KEY
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT, headers=headers) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()


async def get_sentiment_risk_proxies() -> dict[str, Any]:
    """情绪与风险偏好代理原始数据：FNG 指数、BTC 市值占比、USDT/USDC 流量。"""
    try:
        async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
            fng_r = await client.get(
                "https://api.alternative.me/fng/",
                params={"limit": 7, "format": "json"},
            )
            fng_r.raise_for_status()
            fear_greed = fng_r.json()

        coingecko_global = await _cg_get(f"{COINGECKO_BASE}/global")
        usdt_chart = await _cg_get(
            f"{COINGECKO_BASE}/coins/tether/market_chart",
            {"vs_currency": "usd", "days": 30, "interval": "daily"},
        )
        usdc_chart = await _cg_get(
            f"{COINGECKO_BASE}/coins/usd-coin/market_chart",
            {"vs_currency": "usd", "days": 30, "interval": "daily"},
        )

        return {
            "ok": True,
            "raw": {
                "fear_greed": fear_greed,
                "coingecko_global": coingecko_global,
                "usdt_market_chart": usdt_chart,
                "usdc_market_chart": usdc_chart,
            },
            "as_of": _now(),
        }
    except Exception as e:
        return {"ok": False, "error": str(e), "as_of": _now()}
