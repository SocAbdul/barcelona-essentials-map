#!/usr/bin/env python3
"""Download Barcelona essentials from the official Open Data BCN CKAN API.

Sources (Ajuntament de Barcelona, CC BY 4.0):
- fonts (drinking fountains), lavabos-publics (public toilets),
  punts-wifi (wifi hotspots), xarxa-refugis-climatics (climate shelters).
Uses the CKAN datastore_search API (the direct file download returns 403
for some clients). Deduplicates by register/code and writes a compact
snapshot used by the static tool. No personal data.
"""
import html, json, math, re, urllib.parse, urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = "https://opendata-ajuntament.barcelona.cat/data/api/3/action/datastore_search"
# resource_id of the CSV resource in each dataset (see docs/SOURCES.md)
# kind -> (dataset, resource_id, allowed secondary_filters_name or None)
RESOURCES = {
    "water": ("fonts", "8f63c3cf-399a-4a8d-a73d-eb1fca80d7f0", None),
    "toilet": ("lavabos-publics", "d4333031-e42c-4d1a-9ad6-6254359b8f37", None),
    "wifi": ("punts-wifi", "a118d6f8-b33d-4091-94ae-c14b8bb0ecbb", None),
    "shelter": ("xarxa-refugis-climatics", "7ecae024-6cb2-427d-b2d0-e170500e2a38", None),
    "library": ("culturailleure-bibliotequesimuseus", "d4803f9b-5f01-48d5-aeef-4ebbd76c5fd7",
                {"Biblioteques", "Biblioteques municipals"}),
    "civic": ("equipament-cultura-i-lleure", "f3721b17-bf9e-4bdd-853c-cb6200e1b442",
              {"Centres cívics"}),
    "market": ("mercats-municipals", "9caf3470-f325-4079-9884-8bc819104884",
               {"Mercats municipals"}),
    "green": ("punts-verds", "c9d4d10b-97dd-4824-a7d8-5acf068d1cb8", None),
    "green2": ("mediambient-puntsverdsbarri", "452dcd1a-1c4c-4ecd-9370-2fcb687e62ed", None),
    "health": ("sanitat-hospitals-atencio-primaria", "9e135848-eb0a-4bc5-8e60-de558213b3ed",
               {"CAPs", "Centres urgències (CUAPs)"}),
    "play": ("equipament-cultura-i-lleure", "f3721b17-bf9e-4bdd-853c-cb6200e1b442",
             {"Àrees de jocs infantils"}),
    "dogs": ("arees-esbarjo-gossos-bcn", "2a2914ec-7690-4696-a81f-8fff2a691c97", None),
}
LABELS = {"water": "Drinking fountain", "toilet": "Public toilet",
          "wifi": "Free wifi point", "shelter": "Climate shelter",
          "library": "Biblioteca", "civic": "Centre cívic", "market": "Mercat municipal",
          "green": "Punt verd", "health": "CAP", "play": "Àrea de jocs infantils",
          "dogs": "Àrea de gossos"}

def fetch_all(resource_id):
    rows, offset, page = [], 0, 1000
    while True:
        q = urllib.parse.urlencode({"resource_id": resource_id, "limit": page, "offset": offset})
        req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": "barcelona-essentials-map/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            result = json.load(r)["result"]
        rows += result["records"]
        if len(rows) >= result["total"] or not result["records"]:
            return rows, result["total"]
        offset += page

def fnum(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None

def clean_timetable(raw):
    if not raw:
        return ""
    txt = re.sub(r"<[^>]+>", " ", str(raw))
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = txt.replace("Dies Hores ", "").strip()
    return txt[:220]

def normalise(kind, rows, allowed=None):
    seen, out = set(), []
    for r in rows:
        if allowed and r.get("secondary_filters_name") not in allowed:
            continue
        timetable = clean_timetable(r.get("timetable"))
        if kind == "dogs":
            key = r.get("id")
            name = (r.get("espai_verd") or LABELS[kind]).strip()
            lat, lon = fnum(r.get("latitud")), fnum(r.get("longitud"))
            addr = (r.get("adreca") or "").replace("\\\\", " ").strip()
            hood, dist = r.get("nom_barri") or "", r.get("nom_districte") or ""
        elif kind == "water":
            key, name = r.get("CODI"), (r.get("NOM") or "Font de beure").strip()
            lat, lon = fnum(r.get("LATITUD")), fnum(r.get("LONGITUD"))
            addr = " ".join(x for x in [r.get("CARRER"), r.get("NUMERO_CARRER")] if x).strip()
            hood, dist = r.get("NOM_BARRI") or "", r.get("NOM_DISTRICTE") or ""
        else:
            key = str(r.get("register_id") or "").strip("\ufeff ")
            name = (r.get("name") or LABELS[kind]).strip()
            if name in ("Biblioteca", "Centre cívic") and r.get("institution_name"):
                name = f"{name} — {r['institution_name'].strip()}"
            lat, lon = fnum(r.get("geo_epgs_4326_lat")), fnum(r.get("geo_epgs_4326_lon"))
            addr = " ".join(x for x in [r.get("addresses_road_name"),
                                         r.get("addresses_start_street_number")] if x).strip()
            hood = r.get("addresses_neighborhood_name") or ""
            dist = r.get("addresses_district_name") or ""
        if lat is None or lon is None or not (41.3 < lat < 41.5 and 2.05 < lon < 2.3):
            continue
        dedupe = (key or f"{name}|{lat:.5f}|{lon:.5f}")
        if dedupe in seen:
            continue
        dist = {"Horta": "Horta-Guinardó", "Sants": "Sants-Montjuïc",
                "Sarrià": "Sarrià-Sant Gervasi"}.get(dist, dist)
        seen.add(dedupe)
        place = {"type": "green" if kind == "green2" else kind, "name": name,
                 "lat": round(lat, 6), "lon": round(lon, 6),
                 "address": addr, "neighbourhood": hood, "district": dist}
        if timetable:
            place["hours"] = timetable
        out.append(place)
    return out

def haversine_m(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = math.radians(b[0] - a[0]), math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))

def main():
    places, raw_totals = [], {}
    for kind, (dataset, rid, allowed) in RESOURCES.items():
        rows, total = fetch_all(rid)
        raw_totals[kind] = total
        clean = normalise(kind, rows, allowed)
        print(kind, dataset, "raw", total, "clean", len(clean))
        places += clean
    seen, deduped = set(), []
    for p in places:
        k = (p["type"], p["name"], round(p["lat"], 5), round(p["lon"], 5))
        if p["type"] != "green" or k not in seen:
            seen.add(k); deduped.append(p)
    places = deduped
    places.sort(key=lambda p: (p["type"], p["name"]))
    counts = Counter(p["type"] for p in places)
    by_district = {}
    for p in places:
        by_district.setdefault(p["district"] or "Unknown", Counter())[p["type"]] += 1
    sagrada = (41.4036, 2.1744)
    nearest = {}
    for kind in ("water", "toilet", "wifi", "shelter"):
        cands = [p for p in places if p["type"] == kind]
        best = min(cands, key=lambda p: haversine_m(sagrada, (p["lat"], p["lon"])))
        nearest[kind] = {"name": best["name"], "address": best["address"],
                         "distance_m": round(haversine_m(sagrada, (best["lat"], best["lon"])))}
    summary = {"accessed": date.today().isoformat(), "counts": dict(counts),
               "raw_records": raw_totals, "total_places": len(places),
               "by_district": {d: dict(c) for d, c in sorted(by_district.items())},
               "nearest_to_sagrada_familia": nearest,
               "fountains_per_toilet": round(counts["water"] / max(counts["toilet"], 1), 1)}
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "places.json").write_text(json.dumps(places, ensure_ascii=False), encoding="utf-8")
    (ROOT / "data" / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "data" / "places.js").write_text(
        "window.PLACES=" + json.dumps(places, ensure_ascii=False) + ";\n"
        "window.SUMMARY=" + json.dumps(summary, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
