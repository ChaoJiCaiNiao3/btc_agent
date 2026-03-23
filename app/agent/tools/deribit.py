from __future__ import annotations

import re
from datetime import UTC, datetime, timezone
from typing import Any

import httpx

DERIBIT_BASE = "https://www.deribit.com/api/v2/public"
USER_AGENT = "btc-agent/1.0"
DEFAULT_TIMEOUT = 12.0

_MONTH_MAP = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _parse_expiry(instrument_name: str) -> datetime | None:
    m = re.search(r"-(\d{1,2})([A-Z]{3})(\d{2})-", instrument_name)
    if not m:
        return None
    day, mon_str, yr2 = int(m.group(1)), m.group(2), int(m.group(3))
    month = _MONTH_MAP.get(mon_str)
    if not month:
        return None
    try:
        return datetime(2000 + yr2, month, day, 8, 0, tzinfo=timezone.utc)
    except ValueError:
        return None


async def get_option_sentiment(currency: str = "BTC") -> dict[str, Any]:
    """Deribit 期权原始数据（过滤：DTE 7-45天，近ATM ±15%，OI≥10）。"""
    try:
        async with httpx.AsyncClient(
            timeout=DEFAULT_TIMEOUT, headers={"User-Agent": USER_AGENT}
        ) as client:
            r = await client.get(
                f"{DERIBIT_BASE}/get_book_summary_by_currency",
                params={"currency": currency, "kind": "option"},
            )
            r.raise_for_status()
            summary = r.json()

        now = datetime.now(UTC)
        all_results = summary.get("result", [])
        filtered = []

        for c in all_results:
            expiry = _parse_expiry(c.get("instrument_name", ""))
            if expiry is None:
                continue
            dte = (expiry - now).days
            if not (7 <= dte <= 45):
                continue
            underlying = c.get("underlying_price") or 0
            parts = c.get("instrument_name", "").split("-")
            try:
                strike = float(parts[-2])
            except (ValueError, IndexError):
                continue
            if underlying and abs(strike - underlying) / underlying > 0.15:
                continue
            if (c.get("open_interest") or 0) < 10:
                continue
            filtered.append(c)

        return {
            "ok": True,
            "currency": currency,
            "filter": {"dte_min": 7, "dte_max": 45, "moneyness_pct": 15, "min_oi": 10},
            "total_before_filter": len(all_results),
            "total_after_filter": len(filtered),
            "raw": {"book_summary_by_currency": filtered},
            "as_of": _now(),
        }
    except Exception as e:
        return {"ok": False, "error": str(e), "as_of": _now()}
