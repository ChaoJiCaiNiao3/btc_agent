from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

BINANCE_FAPI_BASE = "https://fapi.binance.com"
BINANCE_SPOT_BASE = "https://api.binance.com"
USER_AGENT = "btc-agent/1.0"
DEFAULT_TIMEOUT = 12.0


def _now() -> str:
    return datetime.now(UTC).isoformat()


async def _get(url: str, params: dict | None = None) -> Any:
    async with httpx.AsyncClient(
        timeout=DEFAULT_TIMEOUT, headers={"User-Agent": USER_AGENT}
    ) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()


async def get_derivatives_metrics(
    symbol: str = "BTCUSDT",
    period: str = "5m",
    limit: int = 30,
) -> dict[str, Any]:
    """Binance 合约端原始数据：资金费率、OI、多空比、Taker 比。"""
    try:
        premium_index, open_interest, oi_hist, global_ratio, taker_ratio, funding_hist = (
            await _get(f"{BINANCE_FAPI_BASE}/fapi/v1/premiumIndex", {"symbol": symbol}),
            await _get(f"{BINANCE_FAPI_BASE}/fapi/v1/openInterest", {"symbol": symbol}),
            await _get(
                f"{BINANCE_FAPI_BASE}/futures/data/openInterestHist",
                {"symbol": symbol, "period": period, "limit": limit},
            ),
            await _get(
                f"{BINANCE_FAPI_BASE}/futures/data/globalLongShortAccountRatio",
                {"symbol": symbol, "period": period, "limit": limit},
            ),
            await _get(
                f"{BINANCE_FAPI_BASE}/futures/data/takerlongshortRatio",
                {"symbol": symbol, "period": period, "limit": limit},
            ),
            await _get(
                f"{BINANCE_FAPI_BASE}/fapi/v1/fundingRate",
                {"symbol": symbol, "limit": min(max(limit, 1), 1000)},
            ),
        )
        return {
            "ok": True,
            "symbol": symbol,
            "raw": {
                "premium_index": premium_index,
                "open_interest": open_interest,
                "open_interest_hist": oi_hist,
                "global_long_short_account_ratio": global_ratio,
                "taker_long_short_ratio": taker_ratio,
                "funding_rate_history": funding_hist,
            },
            "as_of": _now(),
        }
    except Exception as e:
        return {"ok": False, "error": str(e), "as_of": _now()}


async def get_orderbook_liquidity(
    symbol: str = "BTCUSDT",
    limit: int = 100,
) -> dict[str, Any]:
    """Binance 现货盘口原始数据：深度档位、买卖价。"""
    try:
        depth, book_ticker = (
            await _get(f"{BINANCE_SPOT_BASE}/api/v3/depth", {"symbol": symbol, "limit": limit}),
            await _get(f"{BINANCE_SPOT_BASE}/api/v3/ticker/bookTicker", {"symbol": symbol}),
        )
        return {
            "ok": True,
            "symbol": symbol,
            "raw": {"depth": depth, "book_ticker": book_ticker},
            "as_of": _now(),
        }
    except Exception as e:
        return {"ok": False, "error": str(e), "as_of": _now()}
