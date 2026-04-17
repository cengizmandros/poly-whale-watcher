"""Polymarket Data API client — fetches wallet trades and positions."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

DATA_API_BASE = "https://data-api.polymarket.com"


@dataclass
class Trade:
    """A single trade from a tracked wallet."""

    wallet: str
    wallet_name: str
    pseudonym: str
    side: str  # BUY or SELL
    size: float
    price: float
    usd_value: float  # size * price
    title: str  # market title
    outcome: str  # "Yes", "No", "Up", etc.
    event_slug: str
    asset_id: str
    timestamp: int
    tx_hash: str

    @property
    def dt(self) -> datetime:
        return datetime.fromtimestamp(self.timestamp, tz=timezone.utc)

    @property
    def age_seconds(self) -> int:
        return int(datetime.now(tz=timezone.utc).timestamp()) - self.timestamp


@dataclass
class Position:
    """A current open position for a wallet."""

    wallet: str
    title: str
    outcome: str
    size: float
    avg_price: float
    current_price: float
    usd_value: float
    pnl: float
    pnl_pct: float


async def fetch_wallet_trades(
    client: httpx.AsyncClient,
    wallet: str,
    *,
    limit: int = 50,
) -> list[Trade]:
    """Fetch recent trades for a specific wallet."""
    try:
        resp = await client.get(
            f"{DATA_API_BASE}/trades",
            params={"user": wallet, "limit": str(limit)},
            timeout=15.0,
        )
        resp.raise_for_status()
        raw = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Data API error for wallet %s: %s", wallet[:10], exc)
        return []

    trades: list[Trade] = []
    for t in raw:
        try:
            size = float(t.get("size", 0))
            price = float(t.get("price", 0))
            trades.append(Trade(
                wallet=t.get("proxyWallet", "").lower(),
                wallet_name=t.get("name", "")[:30],
                pseudonym=t.get("pseudonym", ""),
                side=t.get("side", "?"),
                size=size,
                price=price,
                usd_value=size * price,
                title=t.get("title", "")[:80],
                outcome=t.get("outcome", ""),
                event_slug=t.get("eventSlug", ""),
                asset_id=t.get("asset", ""),
                timestamp=int(t.get("timestamp", 0)),
                tx_hash=t.get("transactionHash", ""),
            ))
        except (ValueError, TypeError) as exc:
            logger.debug("Skipping malformed trade: %s", exc)

    return trades


async def fetch_wallet_positions(
    client: httpx.AsyncClient,
    wallet: str,
    *,
    size_threshold: float = 1.0,
) -> list[Position]:
    """Fetch current open positions for a wallet.

    Note: Polymarket's positions endpoint is undocumented; falls back gracefully.
    """
    try:
        resp = await client.get(
            f"{DATA_API_BASE}/positions",
            params={
                "user": wallet,
                "sizeThreshold": str(size_threshold),
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        raw = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.debug("Positions fetch failed for %s: %s", wallet[:10], exc)
        return []

    positions: list[Position] = []
    for p in raw:
        try:
            size = float(p.get("size", 0))
            avg = float(p.get("avgPrice", 0))
            cur = float(p.get("curPrice", avg))
            usd = size * cur
            cost = size * avg
            pnl = usd - cost
            pnl_pct = (pnl / cost * 100) if cost > 0 else 0.0

            positions.append(Position(
                wallet=wallet.lower(),
                title=p.get("title", "")[:60],
                outcome=p.get("outcome", ""),
                size=size,
                avg_price=avg,
                current_price=cur,
                usd_value=usd,
                pnl=pnl,
                pnl_pct=pnl_pct,
            ))
        except (ValueError, TypeError):
            continue

    # Sort by USD value descending
    positions.sort(key=lambda x: -x.usd_value)
    return positions


async def fetch_wallet_stats(
    client: httpx.AsyncClient,
    wallet: str,
) -> dict:
    """Fetch aggregate stats for a wallet (PnL, volume, etc.)."""
    try:
        resp = await client.get(
            f"{DATA_API_BASE}/value",
            params={"user": wallet},
            timeout=15.0,
        )
        if resp.status_code == 200:
            return resp.json()
    except (httpx.HTTPError, ValueError):
        pass
    return {}
