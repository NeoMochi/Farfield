"""The X-Plane datarefs Farfield reads for milestone 1.

Every name, type and unit below was checked against X-Plane's official dataref
list (developer.x-plane.com/datarefs, Nov 2026). Don't add names from memory:
look them up there first.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Dataref:
    key: str  # our short name
    name: str  # X-Plane's dataref name
    value_type: str  # as listed in the web API: float, double, int, int_array, float_array, data
    note: str = ""


DATAREFS: tuple[Dataref, ...] = (
    Dataref("latitude", "sim/flightmodel/position/latitude", "double", "degrees"),
    Dataref("longitude", "sim/flightmodel/position/longitude", "double", "degrees"),
    Dataref("elevation_m", "sim/flightmodel/position/elevation", "double", "metres above MSL"),
    Dataref("agl_m", "sim/flightmodel/position/y_agl", "float", "metres above ground"),
    Dataref("groundspeed_ms", "sim/flightmodel/position/groundspeed", "float", "m/s"),
    Dataref("ias_kt", "sim/flightmodel/position/indicated_airspeed", "float", "knots indicated"),
    Dataref("heading_mag", "sim/flightmodel/position/mag_psi", "float", "magnetic heading, degrees"),
    Dataref("on_ground", "sim/flightmodel/failures/onground_any", "int", "1 if any gear/skid on ground"),
    Dataref("icao", "sim/aircraft/view/acf_ICAO", "data", "byte[40] string"),
    Dataref("ui_name", "sim/aircraft/view/acf_ui_name", "data", "byte[250] string, X-Plane 12+"),
    Dataref("rel_path", "sim/aircraft/view/acf_relative_path", "data", "path of current .acf, X-Plane 12+"),
    Dataref("fuel_kg", "sim/flightmodel/weight/m_fuel_total", "float", "kg"),
    Dataref("engines", "sim/flightmodel/engine/ENGN_running", "int_array", "int[16], 1 = running"),
    Dataref("paused", "sim/time/paused", "int", "1 if paused"),
)

BY_NAME: dict[str, Dataref] = {d.name: d for d in DATAREFS}
BY_KEY: dict[str, Dataref] = {d.key: d for d in DATAREFS}
