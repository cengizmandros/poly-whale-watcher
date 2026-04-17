"""Wallet watcher — polls tracked wallets, detects new trades, fires alerts."""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import httpx

from .data_api import Trade, fetch_wallet_trades

logger = logging.getLogger(__name__)

STATE_DIR = Path(__file__).parent.parent / "state"
STATE_DIR.mkdir(exist_ok=True)
STATE_FILE = STATE_DIR / "seen_trades.json"


@dataclass
class WatcherState:
    """Tracks which trades we've already seen, so we don't double-alert."""

    seen_tx_hashes: set[str] = field(default_factory=set)

    def load(self) -> None:
        if STATE_FILE.exists():
            try:
                data = json.loads(STATE_FILE.read_text())
                self.seen_tx_hashes = set(data.get("seen", []))
                logger.info("Loaded %d seen trades from state", len(self.seen_tx_hashes))
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Failed to load state: %s", exc)

    def save(self) -> None:
        try:
            STATE_FILE.write_text(json.dumps({
                "seen": list(self.seen_tx_hashes)[-5000:],  # cap to last 5k
            }))
        except OSError as exc:
            logger.warning("Failed to save state: %s", exc)

    def has_seen(self, trade: Trade) -> bool:
        return trade.tx_hash in self.seen_tx_hashes

    def mark_seen(self, trade: Trade) -> None:
        self.seen_tx_hashes.add(trade.tx_hash)


@dataclass
class TrackedWallet:
    """A wallet being monitored."""

    address: str  # 0x...
    label: str = ""  # human-readable name, e.g. "Dropper"
    min_usd_alert: float = 100.0  # ignore trades below this $ threshold

    def __post_init__(self):
        self.address = self.address.lower()
        if not self.label:
            self.label = self.address[:10] + "..."


class WhaleWatcher:
    """Polls a list of wallets, detects new trades, dispatches to callbacks."""

    def __init__(
        self,
        wallets: list[TrackedWallet],
        poll_interval_s: int = 30,
        alert_callback: Callable[[Trade, TrackedWallet], None] | None = None,
    ):
        self.wallets = wallets
        self.poll_interval = poll_interval_s
        self.alert_callback = alert_callback
        self.state = WatcherState()
        self.state.load()
        self._running = False
        # In-memory cache of recent trades per wallet
        self.recent_trades: dict[str, list[Trade]] = {
            w.address: [] for w in wallets
        }

    async def poll_once(self, client: httpx.AsyncClient) -> list[tuple[Trade, TrackedWallet]]:
        """Poll all wallets once, return newly seen trades."""
        new_trades: list[tuple[Trade, TrackedWallet]] = []

        tasks = [
            fetch_wallet_trades(client, w.address, limit=30)
            for w in self.wallets
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for wallet, result in zip(self.wallets, results):
            if isinstance(result, Exception):
                logger.warning("Error polling %s: %s", wallet.label, result)
                continue

            trades: list[Trade] = result
            self.recent_trades[wallet.address] = trades[:20]  # keep 20 most recent

            for trade in trades:
                if self.state.has_seen(trade):
                    continue

                # Mark seen immediately to avoid double-alert on restart
                self.state.mark_seen(trade)

                # Filter by min threshold
                if trade.usd_value < wallet.min_usd_alert:
                    continue

                # Skip very old trades on first run (prevent alert spam)
                if trade.age_seconds > 3600:  # skip trades older than 1 hour
                    continue

                new_trades.append((trade, wallet))

        if new_trades:
            self.state.save()

        return new_trades

    async def run(self) -> None:
        """Main polling loop."""
        self._running = True
        logger.info(
            "WhaleWatcher started: %d wallets, %ds interval",
            len(self.wallets), self.poll_interval,
        )

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(20.0),
            follow_redirects=True,
        ) as client:
            while self._running:
                try:
                    new_trades = await self.poll_once(client)
                    for trade, wallet in new_trades:
                        if self.alert_callback:
                            self.alert_callback(trade, wallet)
                except KeyboardInterrupt:
                    break
                except Exception as exc:
                    logger.exception("Poll error: %s", exc)

                try:
                    await asyncio.sleep(self.poll_interval)
                except KeyboardInterrupt:
                    break

        self.state.save()
        logger.info("WhaleWatcher stopped.")

    def stop(self) -> None:
        self._running = False
