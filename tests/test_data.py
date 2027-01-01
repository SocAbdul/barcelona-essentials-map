import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fetch_data import clean_timetable, haversine_m, normalise, places_js, short_hours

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

# Timetables from Ajuntament de Barcelona / Open Data BCN (CC BY 4.0).
# lavabos-publics and xarxa-refugis-climatics, retrieved 2026-12-31.
def test_opening_hours():
    all_day = (
        '<table class="timetable-table">'
        '<tr class="timetable-header">'
        '<th class="weekdays">Dies</th>'
        '<th class="hours">Hores</th></tr>'
        '<tr>'
        '<td class="timetable-day" rowspan=1><div>Cada dia</div></td>'
        '<td class="timetable-hour" rowspan=1><div>Obert 24 hores</div></td></tr>'
        '</table>'
    )
    weekdays = (
        '<table class="timetable-table">'
        '<tr class="timetable-header">'
        '<th class="weekdays">Dies</th>'
        '<th class="hours">Hores</th></tr>'
        '<tr>'
        '<td class="timetable-day" rowspan=1><div>De dilluns a divendres</div></td>'
        '<td class="timetable-hour" rowspan=1><div>de 08:00 h a 20:00 h</div></td></tr>'
        '</table>'
    )
    split = (
        '<table class="timetable-table">'
        '<tr class="timetable-header">'
        '<th class="weekdays">Dies</th>'
        '<th class="hours">Hores</th></tr>'
        '<tr>'
        '<td class="timetable-day" rowspan=1><div>De dilluns a divendres</div></td>'
        '<td class="timetable-hour" rowspan=1><div>de 09.30&nbsp;h a 15.00&nbsp;h i <br>de 16.30&nbsp;h a 20.00&nbsp;h</div></td></tr>'
        '<tr>'
        '<td class="timetable-day" rowspan=1><div>Dissabte</div></td>'
        '<td class="timetable-hour" rowspan=1><div>de 10.00&nbsp;h a 13.30&nbsp;h</div></td></tr>'
        '</table>'
    )
    assert short_hours(clean_timetable(all_day)) == [["allDay", ""]]
    row = {"register_id": "sample", "name": "Sample", "timetable": weekdays,
           "geo_epgs_4326_lat": "41.4", "geo_epgs_4326_lon": "2.17"}
    place, = normalise("toilet", [row])
    assert short_hours(place["hours"]) == [["monFri", "08:00–20:00"]]
    assert short_hours(clean_timetable(split)) == [
        ["monFri", "09:30–15:00, 16:30–20:00"], ["sat", "10:00–13:30"],
    ]
    assert short_hours("Tots els dies de 00:00 h a 24:00 h") == [["allDay", ""]]

def test_no_partial_or_uncertain_hours():
    seasonal = (
        '<table class="timetable-table">'
        '<tr class="timetable-header">'
        '<th class="period">Període</th>'
        '<th class="weekdays">Dies</th>'
        '<th class="hours">Hores</th></tr>'
        '<tr>'
        '<td class="timetable-period" rowspan=1><div>Del 2 juny al 30 setembre</div></td>'
        '<td class="timetable-day" rowspan=1><div>Cada dia</div></td>'
        '<td class="timetable-hour" rowspan=1><div>Obert 24 hores</div></td></tr>'
        '</table>'
    )
    assert short_hours(clean_timetable(seasonal)) is None
    for text in (
        "", None, "Cada dia De 8.00 hores fins al capvespre",
        "Cada dia de 08:00 h a 24:01 h", "Cada dia de 12.60 h a 18.00 h",
        "Cada dia de 21.00 h a 08.00 h", "Cada dia de 09.00 h a",
        "Cada dia de 10.00 h a 20.00 h i de 12.00 h a 15.00 h",
        "De dilluns a divendres de 08:00 h a 20:00 h excepte festius",
        "De dilluns a divendres de 08:00 h a 20:00 h Dissabte de 09.00 h a",
        "De dilluns a divendres de 08:00 h a 20:00 h Divendres de 10.00 h a 13.00 h",
    ):
        assert short_hours(text) is None, text

def test_browser_hours_match_snapshot():
    data = ROOT / "data"
    places = json.loads((data / "places.json").read_text(encoding="utf-8"))
    summary = json.loads((data / "summary.json").read_text(encoding="utf-8"))
    assert (data / "places.js").read_text(encoding="utf-8") == places_js(places, summary)
