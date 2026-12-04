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

    mode: Literal["script", "manual", "job"] = "script"
    phase: str = "parked"
    paused: bool = False
    time_scale: float = 1.0
    engine_on: bool = False
    target_agl_ft: float = 0.0
    target_speed_kt: float = 0.0
    target_heading: float = 0.0


class FakeSimCommand(BaseModel):
    """A command from the flight emulator panel.

    action: pause | resume | restart | speed | jump | mode | set | engine | refuel | fly_job
    """

    action: Literal["pause", "resume", "restart", "speed", "jump", "mode", "set", "engine", "refuel", "fly_job"]
    value: float | str | bool | None = None
    agl_ft: float | None = Field(default=None, ge=0, le=15000)
    speed_kt: float | None = Field(default=None, ge=0, le=200)
    heading: float | None = None


class LiveState(BaseModel):
    sim: SimStatus = Field(default_factory=SimStatus)
    flight: FlightData | None = None
    fake: FakeSimInfo | None = None
    job: "ActiveJob | None" = None  # the active job's live progress
    career_rev: int = 0  # bumps when anything in GET /api/career changes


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
# Career data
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
    jobs_done: int = 0


class Aircraft(BaseModel):
    """One aircraft in the company fleet."""

    id: str
    type_id: str  # key into career/aircraft.py TYPES
    registration: str
    type_name: str
    category: AircraftCategory
    fuel_kg: float
    fuel_max_kg: float
    hours: float
    xplane_path: str  # where the default aircraft lives in X-Plane (for the "load this" hint)
    location_icao: str  # where it is parked
    location_name: str
    equipment: list[str] = []
    seats: int  # passenger seats
    payload_kg: float  # passengers + cargo it can usually carry with full-ish fuel
    cruise_kt: float


LegKind = Literal["depart", "overfly", "land"]


class Leg(BaseModel):
    name: str
    lat: float
    lon: float
    action: str  # what to do there, in words: "Depart", "Orbit twice", "Deliver cargo"
    kind: LegKind = "overfly"
    radius_nm: float = 0.8  # how close counts as "there"
    icao: str | None = None


JobType = Literal["sightseeing", "survey", "charter", "cargo"]


class Job(BaseModel):
    id: str
    type: JobType
    title: str
    client: str
    client_location: str
    tags: list[str]
    brief: str
    payload: str  # in words: "2 passengers", "40 kg cargo"
    pax: int = 0
    cargo_kg: float = 0
    pay_gbp: float
    estimated_costs_gbp: float
    estimated_fuel_kg: float
    distance_nm: float
    flight_time_min: float
    legs: list[Leg]
    required_equipment: list[str]
    required_category: list[AircraftCategory]
    origin_icao: str
    destination_icao: str


JobStage = Literal["preflight", "flying", "done", "failed"]


class Landing(BaseModel):
    place: str | None  # leg name if it was at a leg, else None (an unplanned landing)
    vs_fpm: float
    rating: str


class ActiveJob(BaseModel):
    """The accepted job and how it's going. Updated live from the sim."""

    job: Job
    stage: JobStage = "preflight"
    message: str = ""  # what to do now, in words
    warnings: list[str] = []
    next_leg: int = 1  # index into job.legs of the next target
    next_leg_distance_nm: float | None = None
    next_leg_bearing: float | None = None  # true bearing, degrees
    flight_time_s: float = 0.0
    fuel_start_kg: float | None = None
    landings: list[Landing] = []
    accepted_at: float = 0.0  # unix time


class JobResult(BaseModel):
    job_id: str
    title: str
    client: str
    outcome: Literal["completed", "failed", "cancelled"]
    reason: str = ""
    pay_gbp: float
    bonus_gbp: float = 0.0
    costs_gbp: float
    cost_lines: list[tuple[str, float]] = []
    net_gbp: float
    reputation_change: int
    flight_time_min: float
    estimated_time_min: float
    fuel_used_kg: float
    landing_vs_fpm: float | None = None
    landing_rating: str | None = None
    finished_at: float = 0.0


class CareerState(BaseModel):
    """Everything the UI needs about the career. GET /api/career."""

    company: Company
    fleet: list[Aircraft]
    offers: list[Job]
    active: ActiveJob | None = None
    last_result: JobResult | None = None
    history: list[JobResult] = []
    region: str
    places: list["MapPlace"] = []


class MapPlace(BaseModel):
    """An airport, heliport or landmark, for the jobs map."""

    id: str
    name: str
    kind: Literal["airport", "heliport", "landmark"]
    lat: float
    lon: float
    note: str = ""


class Goal(BaseModel):
    title: str
    description: str
    progress: float = Field(ge=0, le=1)
    reward: str


LiveState.model_rebuild()
CareerState.model_rebuild()
