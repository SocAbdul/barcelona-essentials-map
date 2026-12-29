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
- No opening-hours parsing yet (the source timetable field is HTML).
