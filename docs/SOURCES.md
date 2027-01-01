# Sources — accessed 2026-12-29

All datasets: **Ajuntament de Barcelona, Open Data BCN, CC BY 4.0**.
Downloaded reproducibly with `scripts/fetch_data.py` via the official CKAN
`datastore_search` API (direct file downloads returned HTTP 403 for this
client; the API returns the same records).

| Layer | Dataset | Records used | Page |
|---|---|---:|---|
| Drinking fountains | `fonts` (2026_Fonts_beure.csv) | 1,760 | https://opendata-ajuntament.barcelona.cat/data/dataset/fonts |
| Public toilets | `lavabos-publics` | 165 | https://opendata-ajuntament.barcelona.cat/data/dataset/lavabos-publics |
| Free wifi | `punts-wifi` (deduplicated by register id) | 620 | https://opendata-ajuntament.barcelona.cat/data/dataset/punts-wifi |
| Climate shelters | `xarxa-refugis-climatics` | 568 | https://opendata-ajuntament.barcelona.cat/data/dataset/xarxa-refugis-climatics |

Definitions: drinking fountains are public fountains connected to the
Aigües de Barcelona potable-water network. Climate shelters are the city's
network of indoor/outdoor spaces to shelter from heat. Wifi points are
municipal Barcelona WiFi access points. Public toilets are the city's
listed public WCs.

## Honest limitations
- Snapshot, not live: a point can be closed, broken or moved. Check on site.
- The public-toilets dataset metadata was last modified in 2023 and the
  wifi CSV resource used here is older than the newest ZIP release; treat
  those two layers as "official list", not a guarantee of opening hours.
- Distances in the tool are straight-line, not walking routes.
- For toilets and climate shelters, the nearest cards use complete weekly
  schedules from the official HTML `timetable` field. The fetch script
  recognises up to two non-overlapping day groups and two time intervals
  per group. It writes the matching schedules to `window.SHORT_HOURS` in
  `data/places.js`. The original place records stay unchanged.
- Cards omit uncertain hours, including holidays, seasonal rules, times
  relative to sunset and overnight intervals. Map popups can show the
  original text for these schedules. Both omit text at the 220-character
  cutoff because the source may continue beyond that point.

## Layers added 2026-12-29 (v3, same official source, CC BY 4.0)

| Layer | Dataset | Filter | Records used |
|---|---|---|---:|
| Libraries | `culturailleure-bibliotequesimuseus` | Biblioteques / Biblioteques municipals | 186 |
| Civic centres | `equipament-cultura-i-lleure` | Centres cívics | 52 |
| Municipal markets | `mercats-municipals` | Mercats municipals | 43 |
| Primary/urgent care | `sanitat-hospitals-atencio-primaria` | CAPs + CUAPs | 62 |
| Green points | `punts-verds` + `mediambient-puntsverdsbarri` | zone + neighbourhood | 34 |
| Play areas | `equipament-cultura-i-lleure` | Àrees de jocs infantils | 939 |
| Dog areas | `arees-esbarjo-gossos-bcn` | all | 92 |

Total snapshot: 4,521 points across 11 layers. Opening hours shown where the
official timetable field exists (HTML stripped to text, truncated).
Note: `equipament-sanitat` CAP rows carry no coordinates, so health uses
`sanitat-hospitals-atencio-primaria` instead. Libraries include specialised
and university libraries listed in the official guide, not only the municipal
network. No OAC layer: no verified geolocated dataset was found in this pass.

## Layers added 2026-12-30 (v4 transport + more, official, CC BY 4.0)

| Layer | Dataset / feed | Records used |
|---|---|---:|
| Metro stations (accesses aggregated, lines where listed) | `transports` | 138 |
| Bus stops (line-at-stop records aggregated by stop, with lines) | `estacions-bus` | 2,384 |
| Tram stops (with lines) | `transports` | 55 |
| FGC stations | `transports` | 33 |
| Rodalies stations (incl. airport train) | `transports` | 26 |
| Bicing stations | B:SM GBFS `station_information` (city open-data copy `informacio-estacions-bicing` is CC BY 4.0 but token-gated/403; GBFS is the same official station list) | 548 |
| Taxi ranks | `equipament-transports-i-serveis-relacionats` (Parades Taxi) | 293 |
| Bike parking | `equipament-transports-i-serveis-relacionats` (Punts d'ancoratge) | 3,236 |
| Pharmacies (official list + hours, NOT on-duty rota) | `sanitat-farmacies` | 1,020 |
| EV charging | `equipament-transports-i-serveis-relacionats` (Punts de recàrrega) | 115 |

Total snapshot: **12,369 points across 21 layers**, accessed 2026-12-30.
Metro/bus/tram rows in the source are accesses or line-at-stop records, so
counts are aggregated stations/stops, not raw rows; metro lines are shown
only where the source names them. Transport includes nearby metropolitan
stations inside the map bounding box (e.g. airport, Badalona), not only the
municipality. Not added: on-duty pharmacies (no verified current rota),
Escoles bressol / casals de gent gran / OAC (no verified geolocated dataset
found in this pass). Title updated to "tot l'essencial de Barcelona a prop
teu" / "todo lo esencial de Barcelona cerca de ti" / "everything essential
in Barcelona near you".
