"""Telegram alert dispatcher for new trades."""

from __future__ import annotations

import logging
import os
import threading

import httpx

from .data_api import Trade
from .watcher import TrackedWallet

logger = logging.getLogger(__name__)


def format_trade_alert(trade: Trade, wallet: TrackedWallet) -> str:
    """Format a trade as a Telegram Markdown message."""
    side_emoji = "🟢 BUY" if trade.side == "BUY" else "🔴 SELL"
    return (
        f"*🐋 WHALE TRADE*\n\n"
        f"*Wallet:* {wallet.label}\n"
        f"*Action:* {side_emoji}\n"
        f"*Market:* {trade.title}\n"
        f"*Outcome:* {trade.outcome}\n"
        f"*Price:* {trade.price:.3f}\n"
        f"*Size:* {trade.size:,.0f} shares\n"
        f"*Value:* *${trade.usd_value:,.0f}*\n\n"
        f"[View on Polymarket](https://polymarket.com/event/{trade.event_slug})"
    )


def send_telegram_alert(trade: Trade, wallet: TrackedWallet) -> None:
    """Send a Telegram notification synchronously (fire-and-forget from callback)."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if not token or not chat_id:
        return  # Silently skip if not configured

    message = format_trade_alert(trade, wallet)

    def _send():
        try:
            resp = httpx.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={
                    "chat_id": chat_id,
                    "text": message,
                    "parse_mode": "Markdown",
                    "disable_web_page_preview": True,
                },
                timeout=10.0,
            )
            if resp.status_code != 200:
                logger.warning("Telegram alert failed: %s", resp.text[:200])
        except httpx.HTTPError as exc:
            logger.warning("Telegram send error: %s", exc)

    # Run in background thread to not block the main async loop
    threading.Thread(target=_send, daemon=True).start()


def make_alert_callback() -> callable:
    """Return a callback suitable for WhaleWatcher that prints + sends Telegram."""
    from rich.console import Console
    console = Console()

    def callback(trade: Trade, wallet: TrackedWallet) -> None:
        side_color = "green" if trade.side == "BUY" else "red"
        console.print(
            f"[bold yellow]🐋[/] [{side_color}]{trade.side}[/] "
            f"[bold]{wallet.label}[/] → "
            f"[cyan]{trade.title[:50]}[/] "
            f"@ {trade.price:.3f} = [bold {side_color}]${trade.usd_value:,.0f}[/]"
        )
        send_telegram_alert(trade, wallet)

    return callback
