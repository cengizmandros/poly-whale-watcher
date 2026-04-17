# Poly Whale Watcher

![Dashboard](docs/dashboard.png)

Track top Polymarket traders in real time. Polls the Polymarket Data API for a configurable list of wallets, detects new trades, displays them in a live Rich terminal dashboard, and optionally fires Telegram alerts.

Built because prediction-market "smart money" is public and on-chain — but nobody wants to refresh 10 browser tabs to see what the whales are doing.

## Features

- **Live terminal dashboard** — Rich-powered, auto-refreshing panels: tracked-wallet summary + unified trade feed
- **Async concurrent polling** — fetches N wallets in parallel, minimal latency between trade → alert
- **Persistent dedup** — remembers seen `tx_hash`es across restarts, so you never get the same alert twice
- **USD threshold filter** — per-wallet floor, ignore dust trades
- **Telegram alerts** — optional, fire-and-forget notifications with Markdown formatting and market links
- **State snapshot** — trades and seen-set persisted to disk, graceful resume

## Architecture

```
poly-whale-watcher/
├── src/
│   ├── data_api.py       # Polymarket Data API client (trades, positions, stats)
│   ├── watcher.py        # Polling loop + dedup state + new-trade detection
│   ├── dashboard.py      # Rich Live dashboard (header + summary + feed)
│   ├── alerts.py         # Telegram dispatcher + console printer
│   └── main.py           # CLI entry point
├── wallets.example.json  # Sample config
├── requirements.txt
└── .env.example
```

## Tech Stack

- **Python 3.10+** (async/await, dataclasses, type hints)
- **httpx** — async HTTP client with timeout/retry semantics
- **Rich** — Live terminal UI with auto-refresh
- **python-dotenv** — env config

No database, no heavy dependencies, no cloud services. Runs on a laptop or a $5 VPS.

## Installation

```bash
git clone https://github.com/cengizmandros/poly-whale-watcher.git
cd poly-whale-watcher
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration

Create `wallets.json` in the project root:

```json
[
  {"address": "0x2461356399fa75b23697097aa0fc45dc32d1f240", "label": "Dropper",     "min_usd_alert": 500},
  {"address": "0x13d99144cc4c9cba0a645a5725319e50cee9819a", "label": "ImJustKen",   "min_usd_alert": 1000},
  {"address": "0xcee02d093c1e3a4407cd4e9d24d22064c58bba71", "label": "Astonishing", "min_usd_alert": 100}
]
```

Per-wallet `min_usd_alert` lets you ignore noise from whales who trade a lot of dust.

Optional Telegram alerts — create `.env` from `.env.example`:

```
TELEGRAM_BOT_TOKEN=...   # from @BotFather
TELEGRAM_CHAT_ID=...     # from /getUpdates
```

## Usage

```bash
# Live Rich dashboard (recommended)
python -m src.main --dashboard

# Headless alerter (console + Telegram)
python -m src.main --alerts

# Quick sanity check (one poll, print, exit)
python -m src.main --test

# Custom interval (default 30s)
python -m src.main --dashboard --interval 15
```

## How to find good wallets to track

Some ways to source wallet addresses worth watching:
- [predictfolio.com](https://predictfolio.com) — leaderboards of top traders
- Polymarket's own leaderboard (polymarket.com/leaderboard)
- Community Discord servers — experienced traders often share their addresses
- On-chain analysis — find wallets that consistently profit on resolved markets

**Don't blind-copy trades.** Top wallets often have edges you can't replicate (insider info, arb strategies, market-making systems). Use this tool to *observe and learn*, not to mirror.

## Example output

```
╭─────────────────────────────────────── POLY WHALE WATCHER ───────────────────────────────────────╮
│                       Live updates every 30s  |  2026-04-17 02:15:34 UTC                          │
╰───────────────────────────────────────────────────────────────────────────────────────────────────╯

┌ Tracked Whales ──────────────────────────────────────────────────────────────────────────────────┐
│ # │ Label             │ Wallet             │ Last Trade              │ 24h Trades │ 24h Volume   │
├───┼───────────────────┼────────────────────┼─────────────────────────┼────────────┼──────────────┤
│ 1 │ Dropper           │ 0x2461356...f240   │ BUY $250 (2m ago)       │ 47         │ $18,540      │
│ 2 │ ImJustKen         │ 0x13d9914...819a   │ BUY $8 (14s ago)        │ 284        │ $2,103       │
│ 3 │ Astonishing       │ 0xcee02d0...ba71   │ BUY $1 (45s ago)        │ 312        │ $412         │
└───┴───────────────────┴────────────────────┴─────────────────────────┴────────────┴──────────────┘

┌ Live Trade Feed ─────────────────────────────────────────────────────────────────────────────────┐
│ Age │ Wallet     │ Side │ Market                              │ Outcome │ Price │ Size │ USD     │
├─────┼────────────┼──────┼─────────────────────────────────────┼─────────┼───────┼──────┼─────────┤
│ 14s │ ImJustKen  │ BUY  │ Bitcoin Up or Down - April 17 4:55PM│ Up      │ 0.760 │ 11   │ $8      │
│ 2m  │ Dropper    │ BUY  │ Will Iran strike Bahrain by Apr 30? │ No      │ 0.025 │ 10K  │ $250    │
└─────┴────────────┴──────┴─────────────────────────────────────┴─────────┴───────┴──────┴─────────┘
```

## Data source notes

- Polymarket's Data API is undocumented but publicly accessible at `data-api.polymarket.com`
- Rate limits are generous for reasonable polling (30s interval with 10 wallets is fine)
- The `/trades` endpoint returns recent trades sorted by timestamp desc; we dedupe by `transactionHash`

## License

MIT
