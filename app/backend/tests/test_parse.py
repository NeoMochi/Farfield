import base64

from farfield.xplane.datarefs import BY_KEY, DATAREFS
from farfield.xplane.parse import (
    DatarefInfo,
    apply_update,
    build_flight,
    decode_value,
    parse_dataref_list,
    parse_error,
    pick_api_version,
)


def test_pick_api_version():
    assert pick_api_version(None) == "v1"  # 12.1.1–12.1.3 have no capabilities endpoint
    assert pick_api_version({"api": {"versions": ["v1", "v2"]}}) == "v2"
    assert pick_api_version({"api": {"versions": ["v1", "v2", "v3"]}}) == "v3"
    assert pick_api_version({"api": {"versions": ["v9"]}}) == "v1"


def test_parse_dataref_list_ignores_unknown_and_bad_rows():
    payload = {
        "data": [
            {"id": 11, "name": "sim/flightmodel/position/latitude", "value_type": "double"},
            {"id": 12, "name": "sim/something/else", "value_type": "float"},
            {"name": "sim/flightmodel/position/longitude"},  # no id
        ]
    }
    out = parse_dataref_list(payload)
    assert list(out) == ["sim/flightmodel/position/latitude"]
    assert out["sim/flightmodel/position/latitude"].id == 11


def test_decode_string_dataref():
    raw = base64.b64encode(b"R22\x00\x00\x00junk").decode()
    assert decode_value(raw, "data") == "R22"
    assert decode_value("not base64!!", "data") in (None, "")
    assert decode_value(3.5, "float") == 3.5


def test_apply_update_merges_only_changed_values():
    infos = {i: DatarefInfo(i, d.name, d.value_type) for i, d in enumerate(DATAREFS, start=100)}
    lat_id = next(i for i, inf in infos.items() if inf.name == BY_KEY["latitude"].name)
    gs_id = next(i for i, inf in infos.items() if inf.name == BY_KEY["groundspeed_ms"].name)
    values = {}
    assert apply_update({"type": "dataref_update_values", "data": {str(lat_id): 50.0, str(gs_id): 10.0}}, infos, values)
    # second message: only groundspeed changed; latitude must be kept. Docs example has a trailing space in a key.
    assert apply_update({"type": "dataref_update_values", "data": {f"{gs_id} ": 20.0}}, infos, values)
    assert values == {"latitude": 50.0, "groundspeed_ms": 20.0}
    assert not apply_update({"type": "result", "success": True}, infos, values)
    assert not apply_update({"type": "dataref_update_values", "data": {"999999": 1}}, infos, values)


def test_build_flight_converts_units():
    f = build_flight(
        {
            "elevation_m": 100.0,
            "agl_m": -0.2,
            "groundspeed_ms": 10.0,
            "heading_mag": 365.0,
            "on_ground": 1,
            "engines": [0, 1, 0],
            "icao": "R22",
            "paused": 0,
        }
    )
    assert round(f.altitude_msl_ft) == 328
    assert f.altitude_agl_ft == 0.0  # never negative
    assert round(f.groundspeed_kt, 2) == 19.44
    assert f.heading_mag_deg == 5.0
    assert f.on_ground is True and f.engines_running is True and f.paused is False
    assert f.aircraft_icao == "R22"
    assert build_flight({}).latitude is None  # missing values stay empty


def test_parse_error():
    e = parse_error(404, {"error_code": "invalid_dataref_name", "error_message": "Dataref x doesn't exist"})
    assert e.status == 404 and e.code == "invalid_dataref_name"
