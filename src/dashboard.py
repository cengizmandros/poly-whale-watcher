"""Live terminal dashboard — Bloomberg-style real-time wallet monitor."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import httpx
from rich.align import Align
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .data_api import Trade, fetch_wallet_trades
from .watcher import TrackedWallet, WhaleWatcher

console = Console()


def _side_color(side: str) -> str:
    return "green" if side.upper() == "BUY" else "red"


def _age_str(age_s: int) -> str:
    if age_s < 60:
        return f"{age_s}s"
    if age_s < 3600:
        return f"{age_s // 60}m"
    if age_s < 86400:
        return f"{age_s // 3600}h"
    return f"{age_s // 86400}d"


def build_header() -> Panel:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return Panel(
        Align.center(
            Text.from_markup(
                f"[bold cyan]POLY WHALE WATCHER[/bold cyan]  |  "
                f"[dim]Live updates every 30s[/dim]  |  "
                f"[yellow]{now}[/yellow]"
            ),
            vertical="middle",
        ),
        border_style="cyan",
        height=3,
    )


def build_wallet_summary(
    wallets: list[TrackedWallet],
    recent_trades: dict[str, list[Trade]],
) -> Panel:
    """Per-wallet summary table."""
    table = Table(
        show_header=True,
        header_style="bold cyan",
        border_style="dim",
        expand=True,
    )
    table.add_column("#", style="dim", width=3)
    table.add_column("Label", style="bold")
    table.add_column("Wallet", style="dim")
    table.add_column("Last Trade", justify="right")
    table.add_column("24h Trades", justify="right")
    table.add_column("24h Volume", justify="right")
    table.add_column("Status", justify="center")

    for i, wallet in enumerate(wallets, 1):
        trades = recent_trades.get(wallet.address, [])
        now_ts = int(datetime.now(tz=timezone.utc).timestamp())
        day_ago = now_ts - 86400

        trades_24h = [t for t in trades if t.timestamp >= day_ago]
        volume_24h = sum(t.usd_value for t in trades_24h)

        if trades:
            last = trades[0]
            last_str = f"[{_side_color(last.side)}]{last.side}[/] ${last.usd_value:,.0f}  ({_age_str(last.age_seconds)} ago)"
        else:
            last_str = "[dim]—[/dim]"

        status = "[green]●[/green] active" if trades_24h else "[yellow]○[/yellow] quiet"

        table.add_row(
            str(i),
            wallet.label,
            f"{wallet.address[:10]}...{wallet.address[-4:]}",
            last_str,
            str(len(trades_24h)),
            f"${volume_24h:,.0f}",
            status,
        )

    return Panel(table, title="[bold]Tracked Whales[/bold]", border_style="cyan")


def build_recent_feed(
    recent_trades: dict[str, list[Trade]],
    wallets: list[TrackedWallet],
    limit: int = 15,
) -> Panel:
    """Unified recent-trades feed across all wallets."""
    # Flatten & sort by timestamp desc
    all_trades: list[tuple[Trade, TrackedWallet]] = []
    label_map = {w.address: w.label for w in wallets}

    for wallet_addr, trades in recent_trades.items():
        wallet = next((w for w in wallets if w.address == wallet_addr), None)
        if wallet is None:
            continue
        for t in trades:
            all_trades.append((t, wallet))

    all_trades.sort(key=lambda x: -x[0].timestamp)
    all_trades = all_trades[:limit]

    table = Table(
        show_header=True,
        header_style="bold cyan",
        border_style="dim",
        expand=True,
    )
    table.add_column("Age", width=5, justify="right")
    table.add_column("Wallet", style="bold", max_width=14)
    table.add_column("Side", width=6, justify="center")
    table.add_column("Market", max_width=45)
    table.add_column("Outcome", max_width=10)
    table.add_column("Price", justify="right", width=7)
    table.add_column("Size", justify="right", width=10)
    table.add_column("USD", justify="right", width=10)

    for trade, wallet in all_trades:
        age = _age_str(trade.age_seconds)
        side_mark = (
            f"[green bold]BUY[/green bold]"
            if trade.side == "BUY"
            else f"[red bold]SELL[/red bold]"
        )
        usd_color = "green" if trade.side == "BUY" else "red"

        table.add_row(
            age,
            wallet.label,
            side_mark,
            trade.title,
            trade.outcome,
            f"{trade.price:.3f}",
            f"{trade.size:,.0f}",
            f"[{usd_color}]${trade.usd_value:,.0f}[/]",
        )

    return Panel(
        table,
        title="[bold]Live Trade Feed[/bold]",
        subtitle="[dim]Most recent across all tracked whales[/dim]",
        border_style="cyan",
    )


def build_layout(
    wallets: list[TrackedWallet],
    recent_trades: dict[str, list[Trade]],
) -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(build_header(), size=3),
        Layout(build_wallet_summary(wallets, recent_trades), size=len(wallets) + 6),
        Layout(build_recent_feed(recent_trades, wallets)),
    )
    return layout


async def run_dashboard(
    wallets: list[TrackedWallet],
    poll_interval_s: int = 30,
) -> None:
    """Run the live dashboard indefinitely."""
    watcher = WhaleWatcher(wallets, poll_interval_s=poll_interval_s)

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(20.0),
        follow_redirects=True,
    ) as client:
        # Initial load
        await watcher.poll_once(client)

        with Live(
            build_layout(wallets, watcher.recent_trades),
            console=console,
            refresh_per_second=1,
            screen=False,
        ) as live:
            while True:
                try:
                    await asyncio.sleep(poll_interval_s)
                    await watcher.poll_once(client)
                    live.update(build_layout(wallets, watcher.recent_trades))
                except KeyboardInterrupt:
                    break
