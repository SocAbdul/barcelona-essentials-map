import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fetch_data import haversine_m, normalise

ROOT = Path(__file__).resolve().parents[1]

def test_haversine_known_distance():
    # Sagrada Família -> Plaça de Catalunya is roughly 1.9 km straight-line
    d = haversine_m((41.4036, 2.1744), (41.3874, 2.1686))
    assert 1700 < d < 2100

def test_normalise_dedupes_and_filters():
    rows = [
        {"register_id": "1", "name": "A", "geo_epgs_4326_lat": "41.40", "geo_epgs_4326_lon": "2.17",
         "addresses_road_name": "Carrer X", "addresses_start_street_number": "1",
         "addresses_neighborhood_name": "N", "addresses_district_name": "Horta"},
        {"register_id": "1", "name": "A dup", "geo_epgs_4326_lat": "41.40", "geo_epgs_4326_lon": "2.17",
         "addresses_road_name": "Carrer X", "addresses_start_street_number": "1",
         "addresses_neighborhood_name": "N", "addresses_district_name": "Horta"},
        {"register_id": "2", "name": "Far away", "geo_epgs_4326_lat": "40.0", "geo_epgs_4326_lon": "2.17",
         "addresses_road_name": "", "addresses_start_street_number": "",
         "addresses_neighborhood_name": "", "addresses_district_name": ""},
    ]
    out = normalise("wifi", rows)
    assert len(out) == 1 and out[0]["district"] == "Horta-Guinardó"

def test_snapshot_integrity():
    places = json.loads((ROOT / "data/places.json").read_text(encoding="utf-8"))
    summary = json.loads((ROOT / "data/summary.json").read_text(encoding="utf-8"))
    assert len(places) == summary["total_places"] > 10000
    assert summary["counts"]["water"] > summary["counts"]["toilet"] * 5
    assert all(41.3 < p["lat"] < 41.5 and 2.05 < p["lon"] < 2.3 for p in places)
    assert all(p["type"] in {"water","toilet","wifi","shelter","library","civic","market","health","green","play","dogs","metro","bus","tram","fgc","rodalies","bicing","taxi","bikepark","pharmacy","evcharge"} for p in places)
