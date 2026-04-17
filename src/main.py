"""Poly Whale Watcher — main CLI entry point."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console

from .alerts import make_alert_callback
from .dashboard import run_dashboard
from .watcher import TrackedWallet, WhaleWatcher

load_dotenv()

console = Console()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

WALLETS_FILE = Path(__file__).parent.parent / "wallets.json"


def load_wallets() -> list[TrackedWallet]:
    """Load wallet list from wallets.json or environment."""
    # Try file first
    if WALLETS_FILE.exists():
        try:
            raw = json.loads(WALLETS_FILE.read_text())
            return [
                TrackedWallet(
                    address=w["address"],
                    label=w.get("label", ""),
                    min_usd_alert=float(w.get("min_usd_alert", 100)),
                )
                for w in raw
            ]
        except (json.JSONDecodeError, KeyError, OSError) as exc:
            console.print(f"[red]Error loading wallets.json: {exc}[/]")

    # Fallback to env var
    env_wallets = os.getenv("TRACKED_WALLETS", "").strip()
    if env_wallets:
        addrs = [a.strip() for a in env_wallets.split(",") if a.strip()]
        return [TrackedWallet(address=a) for a in addrs]

    return []


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Poly Whale Watcher — track Polymarket wallets in real-time",
    )
    parser.add_argument(
        "--dashboard", action="store_true",
        help="Launch live Rich terminal dashboard (recommended)",
    )
    parser.add_argument(
        "--alerts", action="store_true",
        help="Run as headless alerter (console + Telegram, no dashboard)",
    )
    parser.add_argument(
        "--interval", type=int, default=30,
        help="Polling interval in seconds (default: 30)",
    )
    parser.add_argument(
        "--test", action="store_true",
        help="Fetch one round of data and exit (for testing)",
    )
    args = parser.parse_args()

    wallets = load_wallets()
    if not wallets:
        console.print(
            "[bold red]No wallets configured.[/]\n"
            "Create [cyan]wallets.json[/] in project root:\n\n"
            '[dim][\n'
            '  {"address": "0x...", "label": "Dropper", "min_usd_alert": 100},\n'
            '  {"address": "0x...", "label": "ImJustKen", "min_usd_alert": 500}\n'
            ']\n[/dim]\n'
            "Or set TRACKED_WALLETS env var (comma-separated addresses)."
        )
        return

    console.print(
        f"[bold cyan]Poly Whale Watcher[/]\n"
        f"  Tracking: [bold]{len(wallets)}[/] wallet(s)\n"
        f"  Poll interval: [bold]{args.interval}s[/]\n"
        f"  Telegram alerts: [bold]"
        f"{'ENABLED' if os.getenv('TELEGRAM_BOT_TOKEN') else 'disabled'}[/]\n"
    )

    if args.test:
        import httpx
        from .data_api import fetch_wallet_trades

        async def _test():
            async with httpx.AsyncClient(timeout=15) as c:
                for w in wallets[:3]:
                    trades = await fetch_wallet_trades(c, w.address, limit=5)
                    console.print(f"\n[bold]{w.label}[/] ({w.address[:12]}...):")
                    if not trades:
                        console.print("  [dim]No recent trades[/]")
                    for t in trades:
                        console.print(
                            f"  {t.side:4s} ${t.usd_value:>8,.0f} "
                            f"{t.title[:50]}"
                        )
        asyncio.run(_test())
        return

    if args.dashboard:
        try:
            asyncio.run(run_dashboard(wallets, poll_interval_s=args.interval))
        except KeyboardInterrupt:
            console.print("\n[dim]Bye.[/]")
        return

    # Default: alerts mode
    callback = make_alert_callback()
    watcher = WhaleWatcher(wallets, poll_interval_s=args.interval, alert_callback=callback)
    try:
        asyncio.run(watcher.run())
    except KeyboardInterrupt:
        console.print("\n[dim]Bye.[/]")


if __name__ == "__main__":
    main()
