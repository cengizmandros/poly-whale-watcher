"""Generate a README screenshot showing the dashboard in action."""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(__file__).parent / "dashboard.png"
W, H = 1400, 820


def font(size: int, bold: bool = False):
    paths = [
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/lucon.ttf",
        "C:/Windows/Fonts/cour.ttf",
    ]
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


img = Image.new("RGB", (W, H), color=(18, 22, 30))
d = ImageDraw.Draw(img)

# Terminal header bar
d.rectangle([0, 0, W, 42], fill=(34, 38, 48))
d.ellipse([15, 14, 34, 32], fill=(255, 95, 86))
d.ellipse([45, 14, 64, 32], fill=(255, 189, 46))
d.ellipse([75, 14, 94, 32], fill=(39, 201, 63))
f_sm = font(16, bold=True)
d.text((W // 2 - 160, 13), "cengizmandros — poly-whale-watcher", font=f_sm, fill=(170, 170, 170))

# Title banner
f_title = font(24, bold=True)
banner_y = 70
d.rectangle([20, banner_y, W - 20, banner_y + 55], outline=(80, 200, 240), width=2)
title = "   POLY WHALE WATCHER   |   Live updates every 30s   |   2026-04-17 02:15:34 UTC"
d.text((40, banner_y + 15), title, font=f_title, fill=(80, 200, 240))

# --- Tracked Whales Panel ---
panel_y = 150
panel_h = 220
d.rectangle([20, panel_y, W - 20, panel_y + panel_h], outline=(80, 200, 240), width=1)
f_h = font(18, bold=True)
d.text((40, panel_y + 10), "Tracked Whales", font=f_h, fill=(80, 200, 240))

# Table header
f_th = font(16, bold=True)
y = panel_y + 45
cols = [
    ("#", 50),
    ("Label", 130),
    ("Wallet", 230),
    ("Last Trade", 470),
    ("24h", 780),
    ("Volume", 900),
    ("Status", 1050),
]
x = 40
for name, width in cols:
    d.text((x, y), name, font=f_th, fill=(80, 200, 240))
    x += width
d.line([(30, y + 25), (W - 30, y + 25)], fill=(50, 60, 80), width=1)

# Rows
f_row = font(16)
f_bold = font(16, bold=True)
rows = [
    ("1", "Dropper", "0x2461356...f240", "BUY $250 (2m ago)", "47", "$18,540", "● active"),
    ("2", "ImJustKen", "0x13d9914...819a", "BUY $8 (14s ago)", "284", "$2,103", "● active"),
    ("3", "Astonishing", "0xcee02d0...ba71", "BUY $1 (45s ago)", "312", "$412", "● active"),
    ("4", "HolyMoses7", "0x91d9d3b...6c60", "SELL $146 (5m ago)", "28", "$4,215", "● active"),
    ("5", "Hunbet1", "0x2df3505...4ddb", "SELL $1,561 (1m ago)", "12", "$12,840", "● active"),
]
y = panel_y + 80
for row in rows:
    x = 40
    for i, (val, (_, width)) in enumerate(zip(row, cols)):
        if i == 1:
            d.text((x, y), val, font=f_bold, fill=(240, 240, 240))
        elif i == 3:  # Last trade — color by side
            color = (120, 220, 140) if "BUY" in val else (240, 120, 120)
            d.text((x, y), val, font=f_row, fill=color)
        elif i == 6:
            d.text((x, y), val, font=f_row, fill=(120, 220, 140))
        elif i == 2:
            d.text((x, y), val, font=f_row, fill=(130, 130, 130))
        else:
            d.text((x, y), val, font=f_row, fill=(200, 200, 200))
        x += width
    y += 26

# --- Live Trade Feed Panel ---
feed_y = 400
feed_h = 400
d.rectangle([20, feed_y, W - 20, feed_y + feed_h], outline=(80, 200, 240), width=1)
d.text((40, feed_y + 10), "Live Trade Feed", font=f_h, fill=(80, 200, 240))
d.text((40, feed_y + 32), "Most recent across all tracked whales", font=font(13), fill=(130, 130, 130))

# Feed table header
feed_cols = [
    ("Age", 60),
    ("Wallet", 150),
    ("Side", 100),
    ("Market", 560),
    ("Outcome", 120),
    ("Price", 110),
    ("Size", 120),
    ("USD", 150),
]
y = feed_y + 70
x = 40
for name, width in feed_cols:
    d.text((x, y), name, font=f_th, fill=(80, 200, 240))
    x += width
d.line([(30, y + 25), (W - 30, y + 25)], fill=(50, 60, 80), width=1)

# Feed rows
feed_data = [
    ("14s", "ImJustKen", "BUY",  "Bitcoin Up or Down - April 17, 4:55PM-5:00PM ET",   "Up",     "0.760", "11",     "$8"),
    ("45s", "Astonishing", "BUY", "Bitcoin Up or Down - April 17, 4:50PM-4:55PM ET",  "Up",     "0.757", "1",      "$1"),
    ("1m",  "Hunbet1", "SELL", "Will Racing Club de Lens win on 2026-04-17?",         "Yes",    "0.999", "1,561",  "$1,561"),
    ("2m",  "Dropper", "BUY",  "Will Iran strike Bahrain by April 30, 2026?",         "No",     "0.025", "10,000", "$250"),
    ("3m",  "ImJustKen", "BUY", "Will Bitcoin be above $110K on April 18?",           "Yes",    "0.340", "500",    "$170"),
    ("5m",  "HolyMoses7", "SELL", "Will FC Internazionale win on 2026-04-17?",        "Yes",    "0.999", "146",    "$146"),
    ("8m",  "Dropper", "BUY",  "2026 NBA Finals Winner - Lakers?",                     "No",     "0.875", "2,400",  "$2,100"),
    ("12m", "ImJustKen", "BUY", "Bitcoin Up or Down - April 17, 4:45PM-4:50PM ET",    "Down",   "0.240", "35",     "$8"),
    ("14m", "HolyMoses7", "BUY", "2026 Champions League Winner - Real Madrid?",       "Yes",    "0.185", "1,200",  "$222"),
    ("18m", "Hunbet1", "BUY",  "Will Gazprom announce dividend by Q2 2026?",         "No",     "0.620", "800",    "$496"),
]

y = feed_y + 105
for row in feed_data:
    x = 40
    for i, (val, (_, width)) in enumerate(zip(row, feed_cols)):
        side = row[2]
        if i == 2:
            color = (120, 220, 140) if val == "BUY" else (240, 120, 120)
            d.text((x, y), val, font=f_bold, fill=color)
        elif i == 7:  # USD
            color = (120, 220, 140) if side == "BUY" else (240, 120, 120)
            d.text((x, y), val, font=f_bold, fill=color)
        elif i == 1:  # wallet
            d.text((x, y), val, font=f_bold, fill=(240, 240, 240))
        elif i == 3:  # market
            d.text((x, y), val, font=f_row, fill=(180, 220, 240))
        else:
            d.text((x, y), val, font=f_row, fill=(200, 200, 200))
        x += width
    y += 25

img.save(OUT, "PNG", optimize=True)
print(f"Saved: {OUT}")
