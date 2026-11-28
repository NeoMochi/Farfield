"""Data shapes shared by the backend and the UI.

The career models (Company, Aircraft, Job, Goal) mirror
`app/frontend/src/data/mock.ts`. Keep the two in step so milestone 2 can swap
the fake data for real data without changing the UI.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Live flight data
# ---------------------------------------------------------------------------


class FlightData(BaseModel):
    """One snapshot of the user's aircraft, in friendly units.

    The UI never knows whether this came from X-Plane or the fake sim.
    """

    latitude: float | None = None
    longitude: float | None = None
    altitude_msl_ft: float | None = None
    altitude_agl_ft: float | None = None
    groundspeed_kt: float | None = None
    indicated_airspeed_kt: float | None = None
    heading_mag_deg: float | None = None
    on_ground: bool | None = None
    aircraft_icao: str | None = None
    aircraft_name: str | None = None
    aircraft_path: str | None = None
    fuel_kg: float | None = None
    engines_running: bool | None = None
    paused: bool | None = None


SimSource = Literal["xplane", "fake"]
SimStatusName = Literal["connected", "fake", "waiting", "disconnected"]


class SimStatus(BaseModel):
    """Where the data comes from and whether it is flowing.

    - connected:    talking to X-Plane and receiving values
    - fake:         the built-in fake sim is running
    - waiting:      X-Plane answers but no flight is loaded yet
    - disconnected: X-Plane isn't reachable; retrying
    """

    status: SimStatusName = "disconnected"
    source: SimSource = "xplane"
    detail: str = ""
    xplane_version: str | None = None


class FakeSimInfo(BaseModel):
    """State of the fake sim, for the flight emulator panel."""

    mode: Literal["script", "manual"] = "script"
    phase: str = "parked"
    paused: bool = False
    time_scale: float = 1.0
    engine_on: bool = False
    target_agl_ft: float = 0.0
    target_speed_kt: float = 0.0
    target_heading: float = 0.0


class FakeSimCommand(BaseModel):
    """A command from the flight emulator panel.

    action: pause | resume | restart | speed | jump | mode | set | engine | refuel
    """

    action: Literal["pause", "resume", "restart", "speed", "jump", "mode", "set", "engine", "refuel"]
    value: float | str | bool | None = None
    agl_ft: float | None = Field(default=None, ge=0, le=15000)
    speed_kt: float | None = Field(default=None, ge=0, le=200)
    heading: float | None = None


class LiveState(BaseModel):
    sim: SimStatus = Field(default_factory=SimStatus)
    flight: FlightData | None = None
    fake: FakeSimInfo | None = None


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

Currency = Literal["GBP", "USD", "EUR", "SEK", "CAD"]


class Settings(BaseModel):
    xplane_host: str = "localhost"
    xplane_port: int = Field(default=8086, ge=1, le=65535)
    fake_sim: bool = True  # milestone 1: fake sim by default; turn off in Settings to use X-Plane
    weight_unit: Literal["kg", "lb"] = "kg"
    distance_unit: Literal["nm", "km"] = "nm"
    currency: Currency = "GBP"


# ---------------------------------------------------------------------------
# Career data (fake for milestone 1)
# ---------------------------------------------------------------------------

AircraftCategory = Literal[
    "piston_heli",
    "turbine_heli",
    "twin_heli",
    "piston_single",
    "piston_twin",
    "turboprop",
    "jet",
]


class Company(BaseModel):
    name: str
    balance_gbp: float
    base_icao: str
    base_name: str
    hangar_size: int
    reputation: int


class Aircraft(BaseModel):
    id: str
    registration: str
    type_name: str
    category: AircraftCategory
    fuel_kg: float
    fuel_max_kg: float
    hours: float
    xplane_path: str


class Leg(BaseModel):
    name: str
    lat: float
    lon: float
    action: str


class Job(BaseModel):
    id: str
    title: str
    client: str
    client_location: str
    tags: list[str]
    pay_gbp: float
    estimated_costs_gbp: float
    distance_nm: float
    flight_time_min: float
    legs: list[Leg]
    required_equipment: list[str]
    required_category: list[AircraftCategory]


class Goal(BaseModel):
    title: str
    description: str
    progress: float = Field(ge=0, le=1)
    reward: str
