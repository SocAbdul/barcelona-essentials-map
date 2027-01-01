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
    "pharmacy": ("sanitat-farmacies", "b89329ea-81ea-496c-9cd0-6758336e6c20", None),
    "bikepark": ("equipament-transports-i-serveis-relacionats", "dd70f3f8-7abf-4f0a-934c-e2570e53e9cb",
                 {"Punts d'ancoratge de bicicletes"}),
    "evcharge": ("equipament-transports-i-serveis-relacionats", "dd70f3f8-7abf-4f0a-934c-e2570e53e9cb",
                 {"Punts de recàrrega de vehicles elèctrics"}),
    "taxi": ("equipament-transports-i-serveis-relacionats", "dd70f3f8-7abf-4f0a-934c-e2570e53e9cb",
             {"Parades Taxi"}),
}
# Transport layers come from two official Open Data BCN datasets whose rows are
# station accesses / line-at-stop records; they are aggregated to stations/stops.
TRANSPORT_RESOURCES = {
    "transports": "e07dec0d-4aeb-40f3-b987-e1f35e088ce2",   # metro/FGC/tram/RENFE accesses
    "estacions-bus": "2d190658-93ac-4c43-a23f-c5d313b1ae9c",  # bus line-at-stop records
}
BICING_GBFS = "https://barcelona.publicbikesystem.net/customer/gbfs/v2/en/station_information"
LABELS = {"water": "Drinking fountain", "toilet": "Public toilet",
          "wifi": "Free wifi point", "shelter": "Climate shelter",
          "library": "Biblioteca", "civic": "Centre cívic", "market": "Mercat municipal",
          "green": "Punt verd", "health": "CAP", "play": "Àrea de jocs infantils",
          "dogs": "Àrea de gossos", "pharmacy": "Farmàcia",
          "bikepark": "Aparcament de bicicletes", "evcharge": "Punt de recàrrega elèctrica",
          "taxi": "Parada de taxi", "metro": "Estació de metro", "bus": "Parada de bus",
          "tram": "Parada de tramvia", "fgc": "Estació FGC", "rodalies": "Estació Rodalies",
          "bicing": "Estació Bicing"}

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

MAX_HOURS_LENGTH = 220

def clean_timetable(raw):
    if not raw:
        return ""
    txt = re.sub(r"<[^>]+>", " ", str(raw))
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = txt.replace("Dies Hores ", "").strip()
    return txt[:MAX_HOURS_LENGTH]

# Day labels in the two-column "Dies / Hores" timetables. Only combine
# separate rows when they cover disjoint days in the same week.
DAY_GROUPS = {
    "Cada dia": "daily", "Tots els dies": "daily",
    "De dilluns a diumenge": "daily", "De dilluns a diumenges": "daily",
    "De dilluns a dijous": "monThu", "De dilluns a divendres": "monFri",
    "De dilluns a dissabte": "monSat", "De dilluns a dissabtes": "monSat",
    "De dimarts a dissabte": "tueSat", "De dimarts a dissabtes": "tueSat",
    "Divendres": "fri", "Dissabte": "sat", "Diumenge": "sun",
    "Dissabte i diumenge": "weekend",
}
DAY_PAIRS = {("monThu", "fri"), ("monFri", "sat"), ("monFri", "weekend"), ("fri", "weekend")}
CLOCK = r"[0-9]{2}:[0-5][0-9]"
INTERVAL = rf"(?:de |d')({CLOCK}) h a ({CLOCK}) h"

def short_hours(text):
    """Accept one or two complete day groups and retain any midday break."""
    if not text or len(text) >= MAX_HOURS_LENGTH:
        return None
    if text in ("Cada dia Obert 24 hores", "Tots els dies Obert 24 hores", "Cada dia 24 hores"):
        return [["allDay", ""]]
    pieces = re.split(r" (?=(?:Dissabte|Divendres) )", text)
    if len(pieces) > 2:
        return None
    groups = []
    for piece in pieces:
        match = re.fullmatch(rf"(.+?) {INTERVAL}(?: i {INTERVAL})?", piece.replace(".", ":"))
        if not match:
            return None
        label, start, end, start2, end2 = match.groups()
        days = DAY_GROUPS.get(label)
        if not days or not "00:00" <= start < end <= "24:00":
            return None
        if groups and (groups[0][0], days) not in DAY_PAIRS:
            return None
        if days == "daily" and start == "00:00" and end == "24:00" and not start2:
            days, hours = "allDay", ""
        else:
            hours = f"{start}–{end}"
        if start2:
            if not end <= start2 < end2 <= "24:00":
                return None
            hours += f", {start2}–{end2}"
        groups.append([days, hours])
    return groups

def places_js(places, summary):
    # One translation key and time range per day group. Share repeated
    # schedules and keep the original source text in both place snapshots.
    hours = {}
    for place in places:
        text = place.get("hours")
        if place["type"] in ("toilet", "shelter") and text and text not in hours:
            groups = short_hours(text)
            if groups:
                hours[text] = groups
    return (
        "window.PLACES=" + json.dumps(places, ensure_ascii=False) + ";\n"
        "window.SUMMARY=" + json.dumps(summary, ensure_ascii=False) + ";\n"
        "window.SHORT_HOURS=" + json.dumps(hours, ensure_ascii=False, sort_keys=True) + ";\n"
        "window.DATA_VERSION=7;\n"
    )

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
            if lat is None or lon is None:
                lat, lon = fnum(r.get("geo_epgs_4326_x")), fnum(r.get("geo_epgs_4326_y"))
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

def _title(s):
    return " ".join(w if w.isupper() and len(w) <= 3 else w.capitalize()
                    for w in s.strip().split())

def _agg(kind, items):
    """items: (key, name, lat, lon, hood, dist, lines:set) -> aggregated places."""
    groups = {}
    for key, name, lat, lon, hood, dist, lines in items:
        if lat is None or lon is None or not (41.3 < lat < 41.5 and 2.05 < lon < 2.3):
            continue
        g = groups.setdefault(key, {"name": name, "lats": [], "lons": [],
                                    "hood": hood, "dist": dist, "lines": set()})
        g["lats"].append(lat); g["lons"].append(lon); g["lines"] |= lines
        g["hood"] = g["hood"] or hood; g["dist"] = g["dist"] or dist
    out = []
    for g in groups.values():
        place = {"type": kind, "name": g["name"],
                 "lat": round(sum(g["lats"]) / len(g["lats"]), 6),
                 "lon": round(sum(g["lons"]) / len(g["lons"]), 6),
                 "address": "", "neighbourhood": g["hood"], "district": g["dist"]}
        if g["lines"]:
            place["lines"] = ", ".join(sorted(g["lines"],
                key=lambda x: (len(x), x)))
        out.append(place)
    return out

def transport_places():
    places, raw = [], {}
    rows, total = fetch_all(TRANSPORT_RESOURCES["transports"]); raw["transports"] = total
    metro, tram, fgc, rod = [], [], [], []
    for r in rows:
        capa, eq = r.get("NOM_CAPA") or "", (r.get("EQUIPAMENT") or "").strip()
        lat, lon = fnum(r.get("LATITUD")), fnum(r.get("LONGITUD"))
        hood, dist = r.get("NOM_BARRI") or "", r.get("NOM_DISTRICTE") or ""
        if capa.startswith("Metro"):
            m = re.match(r"METRO \(([^)]+)\) - (.+?)-?$", eq)
            if m:
                name, lines = m.group(2).strip(), {m.group(1)}
            else:
                name, lines = eq.split(" (")[0].rstrip("-").strip(), set()
            metro.append((name.lower(), name, lat, lon, hood, dist, lines))
        elif capa == "Tramvia":
            m = re.match(r"TRAMVIA \(([^)]+)\) - (.+?)-?$", eq)
            if m:
                name = _title(m.group(2))
                tram.append((name.lower(), name, lat, lon, hood, dist,
                             {x.strip() for x in m.group(1).split(",")}))
        elif capa.startswith("Ferrocarrils"):
            name = _title(re.sub(r"^FGC - |-$", "", eq))
            fgc.append((name.lower(), name, lat, lon, hood, dist, set()))
        elif capa in ("RENFE", "Tren a l'aeroport"):
            name = _title(re.sub(r"^(RENFE|Tren AEROPORT) - |-$", "", eq))
            rod.append((name.lower(), name, lat, lon, hood, dist, set()))
    places += _agg("metro", metro) + _agg("tram", tram)
    places += _agg("fgc", fgc) + _agg("rodalies", rod)
    rows, total = fetch_all(TRANSPORT_RESOURCES["estacions-bus"]); raw["bus"] = total
    bus = []
    for r in rows:
        m = re.match(r"BUS -(.+?)-", r.get("EQUIPAMENT") or "")
        if not m:
            continue
        lat, lon = fnum(r.get("LATITUD")), fnum(r.get("LONGITUD"))
        bus.append(((r.get("LATITUD"), r.get("LONGITUD")), "Parada de bus",
                    lat, lon, r.get("NOM_BARRI") or "",
                    r.get("NOM_DISTRICTE") or "", {m.group(1)}))
    places += _agg("bus", bus)
    # Bicing: operator GBFS station_information (city open-data copy is CC BY 4.0
    # but token-gated; GBFS is the same official station list, attribution B:SM).
    req = urllib.request.Request(BICING_GBFS, headers={"User-Agent": "barcelona-essentials-map/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        stations = json.load(resp)["data"]["stations"]
    raw["bicing"] = len(stations)
    items = []
    for st in stations:
        cross = st.get("cross_street") or ""
        dist = cross.split("-", 1)[1].split("/")[0] if "-" in cross else ""
        hood = cross.split("/", 1)[1].split("-", 1)[-1] if "/" in cross else ""
        items.append((st.get("station_id"), _title(st.get("name") or "Bicing"),
                      fnum(st.get("lat")), fnum(st.get("lon")), hood, dist, set()))
    bicing = _agg("bicing", items)
    for p in bicing:
        p["address"] = p["name"]
    places += bicing
    return places, raw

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
    tplaces, traw = transport_places()
    raw_totals.update(traw)
    print("transport", {k: sum(1 for p in tplaces if p["type"] == k)
                        for k in ("metro", "bus", "tram", "fgc", "rodalies", "bicing")})
    places += tplaces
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
    (ROOT / "data" / "places.js").write_text(places_js(places, summary), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
