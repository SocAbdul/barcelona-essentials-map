#!/usr/bin/env python3
"""Cover image 1200x627: real point map + headline (for README/LinkedIn)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
places = json.loads((ROOT / "data/places.json").read_text(encoding="utf-8"))
summary = json.loads((ROOT / "data/summary.json").read_text(encoding="utf-8"))
W, H = 1200, 627
img = Image.new("RGB", (W, H), (10, 25, 47))
d = ImageDraw.Draw(img)
def font(size, bold=True):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default()
# map area right side
x0, y0, x1, y1 = 640, 40, 1160, 560
lats = [p["lat"] for p in places]; lons = [p["lon"] for p in places]
colors = {"water": (64, 170, 255), "toilet": (220, 120, 255),
          "wifi": (60, 220, 140), "shelter": (255, 170, 60)}
for p in places:
    x = x0 + (p["lon"] - min(lons)) / (max(lons) - min(lons)) * (x1 - x0)
    y = y1 - (p["lat"] - min(lats)) / (max(lats) - min(lats)) * (y1 - y0)
    r = 3 if p["type"] == "toilet" else 2
    d.ellipse([x - r, y - r, x + r, y + r], fill=colors[p["type"]])
d.text((50, 55), "BCN SOS", font=font(72), fill=(255, 255, 255))
lines = ["Agua, baño, wifi y refugio", "climático cerca de ti"]
for i, t in enumerate(lines):
    d.text((50, 150 + i * 52), t, font=font(40), fill=(190, 220, 255))
c = summary["counts"]
stats = [f"{c['water']:,} fuentes de agua".replace(",", "."),
         f"solo {c['toilet']} lavabos públicos",
         f"{c['wifi']} puntos wifi gratuitos",
         f"{c['shelter']} refugios climáticos"]
for i, t in enumerate(stats):
    d.text((50, 285 + i * 46), "•  " + t, font=font(32), fill=(255, 255, 255))
d.text((50, 500), "3.113 puntos oficiales · Open Data BCN", font=font(28), fill=(255, 200, 90))
d.text((50, 545), "Mapa gratuito, sin registro · Abdullah Fasih", font=font(24, False), fill=(170, 190, 215))
out = ROOT / "assets/cover.png"
img.save(out)
print(out, img.size)
