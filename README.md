# BCN SOS — Barcelona Essentials Map

![BCN SOS cover: map of 12,369 official points in Barcelona — 1,760 drinking fountains, only 165 public toilets, 620 free wifi points, 568 climate shelters](assets/cover.png)

**Everything essential in Barcelona — water, toilet, wifi, shelter, metro, bus, pharmacy — near you, in 30 seconds.**
Free, no sign-up, built only from official Ajuntament de Barcelona open data.

👉 **Try it:** open the live tool at https://socabdul.github.io/barcelona-essentials-map/
(or [`index.html`](index.html) locally), tap **«Usar mi ubicación»**, and you get
the nearest point of each kind with distance and directions. No account, nothing
to install.

## The problem
You land in Barcelona, your bottle is empty, your phone has no data, it is
35 °C — or you simply need a toilet. The city actually publishes all of this,
but scattered across many separate datasets nobody opens on the street.
This project crosses them into one map a non-technical person can use.

## What it crosses (official data, accessed 2026-12-29/30)
- 💧 **1,760 drinking fountains** (`fonts`)
- 🚻 **165 public toilets** (`lavabos-publics`)
- 📶 **620 free wifi points** (`punts-wifi`, deduplicated)
- 🌳 **568 climate shelters** (`xarxa-refugis-climatics`)
- 📚 **186 libraries**, 🏛️ **52 civic centres**, 🧺 **43 municipal markets**,
  🏥 **62 primary/urgent care (CAP/CUAP)**, ♻️ **34 green points**,
  🛝 **939 play areas**, 🐕 **92 dog areas**

- 🚇 **138 metro stations**, 🚌 **2,384 bus stops** (with lines), 🚊 **55 tram stops**,
  🚆 **33 FGC** + **26 Rodalies** stations, 🚲 **548 Bicing stations**,
  🚕 **293 taxi ranks**, 🅿️ **3,236 bike-parking points**
- 💊 **1,020 pharmacies** (official list with hours; not an on-duty rota),
  🔌 **115 EV charging points**

**12,369 points across 21 official layers**, grouped in the tool as
Essentials / Transport / Facilities / Neighbourhood & family, with heat mode,
favourites, radius statistics and CA/ES/EN. Installable as a basic PWA.
Transport accesses/line-at-stop records are aggregated to stations/stops;
Bicing comes from the operator GBFS feed (B:SM), the rest from Open Data BCN.

Sources: Open Data BCN, Ajuntament de Barcelona, **CC BY 4.0**; Bicing station list via B:SM GBFS.
Full provenance and limitations: [`docs/SOURCES.md`](docs/SOURCES.md).
Spanish quick guide: [`docs/GUIA-ES.md`](docs/GUIA-ES.md).

## Version v4 (2026-12-30)
Public transport added (metro, bus with lines, tram, FGC, Rodalies, Bicing,
taxi ranks, bike parking, EV charging) plus pharmacies, libraries, civic
centres, markets, primary/urgent care, green points, play and dog areas:
**12,369 points across 21 official layers**, open filters with names and
counters, search by postcode / neighbourhood / street / station, CA/ES/EN,
mobile first, heat mode toggle, versioned cache. Offered free to the
Ajuntament de Barcelona for its official channels.

## Verified findings
- **Toilets are the scarce essential:** 1,760 fountains vs only **165 public
  toilets — 10.7 fountains for every toilet**. Ciutat Vella has the most
  toilets (38); Les Corts has 5.
- From the **Sagrada Família**, every essential is within **300 m**
  straight-line: wifi 79 m (Provença/Marina), fountain 98 m (Mallorca 406),
  climate shelter 233 m (Lepant 276), public toilet 279 m (Nàpols 244).
- Sant Martí has the most fountains (327); Eixample the most wifi points (188)
  and climate shelters (98).

## How it works
- `index.html` — static tool (Leaflet + OpenStreetMap), geolocation, presets,
  layer filters, click-anywhere search, nearest-of-each-kind cards.
- `scripts/fetch_data.py` — reproducible download from the official CKAN API;
  deduplicates, normalises district names, writes `data/places.json`,
  `data/places.js` and `data/summary.json`.
- `scripts/make_cover.py` — regenerates the cover image from the real points.
- `tests/test_data.py` — distances, deduplication, timetable examples and snapshot checks.

```bash
python3 scripts/fetch_data.py   # refresh the snapshot from Open Data BCN
python3 -m pytest tests/ -q     # run the tests
python3 -m http.server          # then open http://localhost:8000
```

## Honest limitations
Snapshot, not live: a fountain can be broken, a toilet closed. Distances are
straight-line, not walking routes. The toilets dataset metadata is from 2023
and the wifi layer uses the CSV resource — see `docs/SOURCES.md`.

The nearest toilet and climate shelter cards show a short schedule when the
city publishes simple weekly hours. Breaks and Saturday hours stay separate.
A missing line means the schedule is unavailable or too complex to summarise.
Check the map popup for complete seasonal or holiday information when available.
Always check opening times on site.

## Collaborate
Try it with a real case — your street, your trip, your grandparents' barrio —
and open an issue if a point is missing, closed or wrong. Especially welcome:
more timetable examples, Catalan/English UI, accessibility (step-free toilets),
and adding shaded benches from official sources.

## Licence
Code: MIT (`LICENSE`). Data and documentation: CC BY 4.0, attribution to
Ajuntament de Barcelona / Open Data BCN and to this project.

Made by **Abdullah Fasih** (Barcelona) — data science student at UOC, working
with local commerce by the Sagrada Família. Part of a weekly series of useful
open-data tools for the city.
