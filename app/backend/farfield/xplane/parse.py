"""Pure functions that turn X-Plane web API JSON into Farfield data.

No networking here, so it's easy to test.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from typing import Any

from ..models import FlightData
from .datarefs import BY_NAME

M_TO_FT = 3.280839895
MS_TO_KT = 1.943844492


class XPlaneAPIError(Exception):
    """X-Plane answered with an error payload."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message


@dataclass(frozen=True)
class DatarefInfo:
    id: int
    name: str
    value_type: str


def pick_api_version(capabilities: dict[str, Any] | None) -> str:
    """Choose the newest API version we know that X-Plane offers.

    `/api/capabilities` only exists from X-Plane 12.1.4; before that (12.1.1+)
    only v1 exists, so a missing capabilities answer means v1.
    """
    if not capabilities:
        return "v1"
    offered = capabilities.get("api", {}).get("versions", []) or []
    for v in ("v3", "v2", "v1"):
        if v in offered:
            return v
    return "v1"


def xplane_version(capabilities: dict[str, Any] | None) -> str | None:
    if not capabilities:
        return None
    return capabilities.get("x-plane", {}).get("version")


def parse_dataref_list(payload: dict[str, Any]) -> dict[str, DatarefInfo]:
    """Parse `GET /datarefs` → {name: DatarefInfo}. Unknown names are ignored."""
    out: dict[str, DatarefInfo] = {}
    for item in payload.get("data", []) or []:
        try:
            info = DatarefInfo(id=int(item["id"]), name=str(item["name"]), value_type=str(item.get("value_type", "")))
        except (KeyError, TypeError, ValueError):
            continue
        if info.name in BY_NAME:
            out[info.name] = info
    return out


def parse_error(status: int, payload: Any) -> XPlaneAPIError:
    if isinstance(payload, dict):
        return XPlaneAPIError(status, str(payload.get("error_code", "unknown")), str(payload.get("error_message", "")))
    return XPlaneAPIError(status, "unknown", str(payload)[:200])


def decode_value(raw: Any, value_type: str) -> Any:
    """Decode one value as sent by X-Plane.

    `data` datarefs (byte arrays, used for strings) arrive base64-encoded.
    """
    if raw is None:
        return None
    if value_type == "data":
        if not isinstance(raw, str):
            return None
        try:
            b = base64.b64decode(raw, validate=False)
        except (binascii.Error, ValueError):
            return None
        return b.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()
    return raw


def apply_update(
    message: dict[str, Any],
    id_to_info: dict[int, DatarefInfo],
    values: dict[str, Any],
) -> bool:
    """Merge a WebSocket `dataref_update_values` message into `values`.

    `values` is keyed by our short keys (see datarefs.py). X-Plane only sends
    values that changed since the last message, so we merge rather than replace.
    Returns True if anything was merged.
    """
    if message.get("type") != "dataref_update_values":
        return False
    data = message.get("data") or {}
    changed = False
    for raw_id, raw_value in data.items():
        try:
            dref_id = int(str(raw_id).strip())
        except ValueError:
            continue
        info = id_to_info.get(dref_id)
        if info is None:
            continue
        values[BY_NAME[info.name].key] = decode_value(raw_value, info.value_type)
        changed = True
    return changed


def _num(v: Any) -> float | None:
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        return float(v)
    return None


def build_flight(values: dict[str, Any]) -> FlightData:
    """Convert raw dataref values (keyed by short key) to FlightData."""
    elev = _num(values.get("elevation_m"))
    agl = _num(values.get("agl_m"))
    gs = _num(values.get("groundspeed_ms"))
    heading = _num(values.get("heading_mag"))
    on_ground = values.get("on_ground")
    paused = values.get("paused")
    engines = values.get("engines")
    if isinstance(engines, list):
        engines_running: bool | None = any(bool(e) for e in engines)
    elif isinstance(engines, (int, float)):
        engines_running = bool(engines)
    else:
        engines_running = None

    return FlightData(
        latitude=_num(values.get("latitude")),
        longitude=_num(values.get("longitude")),
        altitude_msl_ft=None if elev is None else elev * M_TO_FT,
        altitude_agl_ft=None if agl is None else max(0.0, agl * M_TO_FT),
        groundspeed_kt=None if gs is None else max(0.0, gs * MS_TO_KT),
        indicated_airspeed_kt=_num(values.get("ias_kt")),
        heading_mag_deg=None if heading is None else heading % 360.0,
        on_ground=None if on_ground is None else bool(on_ground),
        aircraft_icao=values.get("icao") or None,
        aircraft_name=values.get("ui_name") or None,
        aircraft_path=values.get("rel_path") or None,
        fuel_kg=_num(values.get("fuel_kg")),
        engines_running=engines_running,
        paused=None if paused is None else bool(paused),
    )
