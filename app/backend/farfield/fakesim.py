"""A fake X-Plane for developing without the sim.

An R22 parked at Newquay (EGHQ) runs a scripted flight on repeat:
sit with engine off → start up → lift off → fly a loop of about 3 nm → land →
shut down. It produces the same raw dataref values X-Plane would, so the rest
of the app treats it exactly like the real thing.

It can also fly the active job's route by itself ("job" mode), so the whole
job loop can be tested without X-Plane, and it pretends to be whichever
default aircraft the company owns.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from .career.aircraft import TYPES, AircraftType
from .career.geo import bearing_deg, distance_nm
from .models import FlightData, Leg
from .xplane.parse import M_TO_FT, MS_TO_KT, build_flight

# Newquay (EGHQ), on the apron next to runway 30
BASE_LAT = 50.4406
BASE_LON = -4.9954
GROUND_FT = 384.0
START_HEADING = 301.0

FUEL_START_KG = 60.2  # ~22 US gal of avgas
FUEL_MAX_KG = 79.0  # R22 Beta II, ~29 US gal
FUEL_BURN_KG_PER_H = 30.0

CRUISE_KT = 70.0
CRUISE_AGL_FT = 700.0
LOOP_RADIUS_NM = 0.5

# Script timings (seconds)
T_ENGINE_START = 8.0
T_LIFT_OFF = 25.0
T_LANDED_HOLD = 15.0  # running on the ground after landing
T_SHUTDOWN_HOLD = 10.0  # engine off before the script restarts

NM_TO_M = 1852.0
EARTH_R_M = 6_371_000.0


PHASES = ("parked", "startup", "takeoff", "cruise", "approach", "landed", "shutdown")


@dataclass
class FakeSim:
    """Deterministic fake flight. Call `step(dt)` then `values()`.

    Two modes:
    - script: the scripted loop described above, on repeat
    - manual: you set target altitude, speed and heading (from the flight
      emulator panel) and the aircraft eases towards them
    """

    mode: str = "script"
    time_scale: float = 1.0
    engine_on_manual: bool = False
    target_agl_ft: float = 0.0
    target_speed_kt: float = 0.0
    target_heading: float = START_HEADING
    t: float = 0.0
    phase: str = "parked"
    phase_t: float = 0.0
    distance_m: float = 0.0  # along the loop
    speed_ms: float = 0.0
    agl_ft: float = 0.0
    fuel_kg: float = FUEL_START_KG
    paused: bool = False
    profile: AircraftType = field(default_factory=lambda: TYPES["r22"])
    route: list[Leg] = field(default_factory=list)
    route_i: int = 0
    _lat: float = BASE_LAT
    _lon: float = BASE_LON
    _heading: float = START_HEADING
    _touched: bool = False
    _final: bool = False
    _history: list[str] = field(default_factory=list)

    @property
    def loop_length_m(self) -> float:
        return 2 * math.pi * LOOP_RADIUS_NM * NM_TO_M

    def _set_phase(self, phase: str) -> None:
        self.phase = phase
        self.phase_t = 0.0
        self._history.append(phase)

    @property
    def engine_on(self) -> bool:
        if self.mode == "manual":
            return self.engine_on_manual
        if self.mode == "job":
            return self.phase not in ("job_hold", "job_parked", "job_done")
        return self.phase not in ("parked", "shutdown")

    @property
    def display_phase(self) -> str:
        """Friendlier phase name for the emulator panel."""
        if self.mode == "manual":
            if self.agl_ft >= 1.0:
                return "airborne"
            return "running" if self.engine_on else "parked"
        if self.mode == "job":
            n = len(self.route) - 1
            return {
                "job_hold": "job: waiting at the start",
                "job_parked": "job: parked",
                "job_startup": "job: starting up",
                "job_wait": f"job: on the ground, leg {self.route_i} of {n} next",
                "job_done": "job: done",
            }.get(self.phase, f"job: leg {self.route_i} of {n}")
        if self.phase == "flying":
            p = self.distance_m / self.loop_length_m
            return "takeoff" if p < 0.15 else ("approach" if p > 0.8 else "cruise")
        return self.phase

    def step(self, dt: float) -> None:
        dt *= self.time_scale
        if self.paused or dt <= 0:
            return
        self.t += dt
        self.phase_t += dt
        if self.mode == "manual":
            self._step_manual(dt)
            return
        if self.mode == "job":
            self._step_job(dt)
            return
        if self.engine_on:
            self.fuel_kg = max(0.0, self.fuel_kg - FUEL_BURN_KG_PER_H * dt / 3600.0)

        if self.phase == "parked" and self.phase_t >= T_ENGINE_START:
            self._set_phase("startup")
        elif self.phase == "startup" and self.phase_t >= T_LIFT_OFF - T_ENGINE_START:
            self._set_phase("flying")
        elif self.phase == "flying":
            self._fly(dt)
        elif self.phase == "landed" and self.phase_t >= T_LANDED_HOLD:
            self._set_phase("shutdown")
        elif self.phase == "shutdown" and self.phase_t >= T_SHUTDOWN_HOLD:
            self._reset_for_next_loop()

    def _fly(self, dt: float) -> None:
        cruise_ms = CRUISE_KT / MS_TO_KT
        accel = 1.2  # m/s² (gentle)
        remaining = self.loop_length_m - self.distance_m
        # Accelerate to cruise, then slow so we stop exactly at the end.
        stop_speed = math.sqrt(max(0.0, 2 * accel * remaining))
        target = min(cruise_ms, stop_speed)
        if self.speed_ms < target:
            self.speed_ms = min(target, self.speed_ms + accel * dt)
        else:
            self.speed_ms = target
        # Hover-taxi creep so we never stall short of the end.
        self.speed_ms = max(self.speed_ms, 0.6 if remaining > 0.5 else 0.0)
        self.distance_m = min(self.loop_length_m, self.distance_m + self.speed_ms * dt)

        p = self.distance_m / self.loop_length_m
        climb = _smoothstep(0.0, 0.15, p)
        descend = 1.0 - _smoothstep(0.85, 1.0, p)
        lift = _smoothstep(0.0, 4.0, self.phase_t)  # vertical lift-off first
        self.agl_ft = CRUISE_AGL_FT * min(climb, descend) * lift + 6.0 * lift * descend

        self._place_on_loop(p)
        if self.distance_m >= self.loop_length_m - 0.01:
            self.speed_ms = 0.0
            self.agl_ft = 0.0
            self._lat, self._lon = BASE_LAT, BASE_LON
            self._heading = START_HEADING
            self._set_phase("landed")

    def _place_on_loop(self, p: float) -> None:
        """Clockwise circle that starts and ends at the base, heading 301°."""
        r = LOOP_RADIUS_NM * NM_TO_M
        # Centre lies 90° right of the initial heading.
        c_bearing = math.radians(START_HEADING + 90.0)
        cx, cy = r * math.sin(c_bearing), r * math.cos(c_bearing)  # east, north (m)
        # Angle from centre to aircraft, starting pointing back at the base.
        a0 = c_bearing + math.pi
        a = a0 + 2 * math.pi * p  # clockwise in compass terms
        x, y = cx + r * math.sin(a), cy + r * math.cos(a)
        self._lat = BASE_LAT + math.degrees(y / EARTH_R_M)
        self._lon = BASE_LON + math.degrees(x / (EARTH_R_M * math.cos(math.radians(BASE_LAT))))
        self._heading = (math.degrees(a) + 90.0) % 360.0

    # -------------------------------------------------------- manual mode

    def _step_manual(self, dt: float) -> None:
        if self.engine_on:
            self.fuel_kg = max(0.0, self.fuel_kg - FUEL_BURN_KG_PER_H * dt / 3600.0)
        flying_possible = self.engine_on and self.fuel_kg > 0
        tgt_agl = self.target_agl_ft if flying_possible else 0.0
        tgt_spd = self.target_speed_kt if flying_possible else 0.0
        # Can't move forward much on skids: on the ground, speed stays 0.
        if self.agl_ft < 1.0 and tgt_agl < 1.0:
            tgt_spd = 0.0
        self.agl_ft = _approach(self.agl_ft, max(0.0, tgt_agl), 1000.0 / 60.0 * dt)  # 1000 fpm
        spd_kt = _approach(self.speed_ms * MS_TO_KT, max(0.0, tgt_spd), 4.0 * dt)
        self.speed_ms = spd_kt / MS_TO_KT
        if self.agl_ft >= 1.0 or self.speed_ms > 0.1:
            diff = (self.target_heading - self._heading + 540.0) % 360.0 - 180.0
            turn = max(-6.0 * dt, min(6.0 * dt, diff))  # 6°/s
            self._heading = (self._heading + turn) % 360.0
        self._move(self.speed_ms * dt, self._heading)

    def _move(self, dist_m: float, heading_deg: float) -> None:
        h = math.radians(heading_deg)
        self._lat += math.degrees(dist_m * math.cos(h) / EARTH_R_M)
        self._lon += math.degrees(dist_m * math.sin(h) / (EARTH_R_M * math.cos(math.radians(self._lat))))

    # ----------------------------------------------------------- job mode

    def fly_route(self, legs: list[Leg], profile: AircraftType | None = None, hold: bool = False) -> None:
        """Put the aircraft at the first leg and fly the route by itself.

        With hold=True it waits there, engine off, until `go()`.
        """
        if len(legs) < 2:
            raise ValueError("a route needs at least two legs")
        if profile:
            self.profile = profile
        self.mode = "job"
        self.paused = False
        self.route = list(legs)
        self.route_i = 1
        self.speed_ms = 0.0
        self.agl_ft = 0.0
        self.fuel_kg = max(self.fuel_kg, self.profile.fuel_max_kg * 0.75)
        self._lat, self._lon = legs[0].lat, legs[0].lon
        self._heading = bearing_deg(legs[0].lat, legs[0].lon, legs[1].lat, legs[1].lon)
        self._touched = self._final = False
        self._set_phase("job_hold" if hold else "job_parked")

    def go(self) -> None:
        """Start flying a route loaded with hold=True."""
        if self.mode == "job" and self.phase == "job_hold":
            self._set_phase("job_parked")

    def _step_job(self, dt: float) -> None:
        p = self.profile
        if self.engine_on:
            self.fuel_kg = max(0.0, self.fuel_kg - p.burn_kg_h * dt / 3600.0)
        if self.phase == "job_hold":
            return
        if self.phase == "job_parked":
            if self.phase_t >= 3.0:
                self._set_phase("job_startup")
            return
        if self.phase == "job_startup":
            if self.phase_t >= 6.0:
                self._set_phase("job_fly")
            return
        if self.phase == "job_wait":
            if self.phase_t >= 15.0:
                self._set_phase("job_fly")
            return
        if self.phase == "job_done":
            return

        leg = self.route[self.route_i]
        heli = p.is_heli
        d_nm = distance_nm(self._lat, self._lon, leg.lat, leg.lon)
        cruise_agl = 700.0 if heli else 1000.0
        landing = leg.kind == "land"

        # Where to point, how fast, how high
        if landing:
            want_agl = min(cruise_agl, d_nm * 300.0)  # about a 3° approach
            if heli:
                want_kt = min(p.cruise_kt, max(3.0 if d_nm > 0.01 else 0.0, d_nm * 60.0))
            else:
                want_kt = min(p.cruise_kt, 65.0 + d_nm * 30.0)
        else:
            want_agl, want_kt = cruise_agl, p.cruise_kt
        if landing and (d_nm < (0.05 if heli else 0.5) or self._touched):
            self._final = True  # committed: no going round
        if self._final:
            want_agl = 0.0
            if heli:
                want_kt = 0.0  # stop and come straight down
        steer = heli or not self._final
        if steer and (self.agl_ft > 0 or heli or self.speed_ms > 0.5):
            target_hdg = bearing_deg(self._lat, self._lon, leg.lat, leg.lon)
            diff = (target_hdg - self._heading + 540.0) % 360.0 - 180.0
            turn = max(-6.0 * dt, min(6.0 * dt, diff))
            self._heading = (self._heading + turn) % 360.0

        on_ground = self.agl_ft <= 0.0
        kt = self.speed_ms * MS_TO_KT
        if not heli and landing and on_ground and kt > 0 and self._touched:
            kt = max(0.0, kt - 3.0 * dt)  # braking after touchdown
        else:
            kt = _approach(kt, want_kt, (4.0 if not heli else 3.0) * dt)
        self.speed_ms = kt / MS_TO_KT

        # Vertical: climb 800 fpm, descend 600 fpm, flare to 100 fpm near the ground
        can_climb = heli or kt >= 55.0 or not on_ground
        if want_agl > self.agl_ft and can_climb and not (self._touched and landing):
            self.agl_ft = min(want_agl, self.agl_ft + 800.0 / 60.0 * dt)
        elif want_agl < self.agl_ft:
            rate = 100.0 if self.agl_ft < 40.0 else 600.0
            self.agl_ft = max(want_agl, self.agl_ft - rate / 60.0 * dt)
        if self.agl_ft <= 0.0:
            self.agl_ft = 0.0
            if landing and not on_ground:
                self._touched = True
        else:
            if not landing:
                self._touched = False
        self._move(self.speed_ms * dt, self._heading)

        # Leg reached?
        if not landing and d_nm <= 0.5 and self.agl_ft > 0:
            self.route_i += 1
        elif landing and self._touched and self.agl_ft <= 0.0 and self.speed_ms * MS_TO_KT < 0.5:
            self.speed_ms = 0.0
            self._touched = False
            self._final = False
            self.route_i += 1
            if self.route_i >= len(self.route):
                self.route_i = len(self.route) - 1
                self._set_phase("job_done")
            else:
                self._set_phase("job_wait")

    # ------------------------------------------------------------ controls

    def set_mode(self, mode: str) -> None:
        if mode not in ("script", "manual") or mode == self.mode:
            return
        if self.mode == "job" and mode == "manual":
            self.phase = "flying" if self.agl_ft > 0 else "landed"
        self.mode = mode
        if mode == "manual":
            # Carry on from wherever the script left the aircraft.
            self.engine_on_manual = self.phase not in ("parked", "shutdown")
            self.target_agl_ft = self.agl_ft
            self.target_speed_kt = self.speed_ms * MS_TO_KT
            self.target_heading = self._heading
        else:
            self.restart()

    def restart(self) -> None:
        if self.mode == "job":
            self.mode = "script"
        self._lat, self._lon, self._heading = BASE_LAT, BASE_LON, START_HEADING
        self.paused = False
        self._reset_for_next_loop()

    def jump(self, phase: str) -> None:
        """Jump the script to a phase (switches back to script mode)."""
        if phase not in PHASES:
            raise ValueError(f"unknown phase {phase!r}")
        self.mode = "script"
        self.speed_ms = 0.0
        self.agl_ft = 0.0
        self.distance_m = 0.0
        self._lat, self._lon, self._heading = BASE_LAT, BASE_LON, START_HEADING
        if phase in ("takeoff", "cruise", "approach"):
            p = {"takeoff": 0.0, "cruise": 0.3, "approach": 0.8}[phase]
            self._set_phase("flying")
            self.distance_m = p * self.loop_length_m
            if p > 0:
                self.phase_t = 10.0
                self.speed_ms = CRUISE_KT / MS_TO_KT
                self.agl_ft = CRUISE_AGL_FT
                self._place_on_loop(p)
        else:
            self._set_phase(phase)

    def refuel(self) -> None:
        self.fuel_kg = self.profile.fuel_max_kg

    def _reset_for_next_loop(self) -> None:
        self.distance_m = 0.0
        self.speed_ms = 0.0
        self.agl_ft = 0.0
        self.fuel_kg = FUEL_START_KG
        self._set_phase("parked")

    # -------------------------------------------------------------- outputs

    def values(self) -> dict[str, Any]:
        """Raw values keyed like datarefs.py, in X-Plane's own units."""
        on_ground = self.agl_ft < 1.0
        engine_on = self.engine_on
        msl_ft = GROUND_FT + self.agl_ft
        ias_kt = self.speed_ms * MS_TO_KT * (1.0 if not on_ground else 0.0)
        return {
            "latitude": self._lat,
            "longitude": self._lon,
            "elevation_m": msl_ft / M_TO_FT,
            "agl_m": self.agl_ft / M_TO_FT,
            "groundspeed_ms": self.speed_ms,
            "ias_kt": ias_kt,
            "heading_mag": self._heading,
            "on_ground": 1 if on_ground else 0,
            "icao": self.profile.icao,
            "ui_name": self.profile.name,
            "rel_path": self.profile.fake_path,
            "fuel_kg": self.fuel_kg,
            "engines": [1 if engine_on else 0] + [0] * 15,
            "paused": 1 if self.paused else 0,
        }

    def flight(self) -> FlightData:
        return build_flight(self.values())


def _smoothstep(a: float, b: float, x: float) -> float:
    if b == a:
        return 1.0 if x >= b else 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _approach(current: float, target: float, max_step: float) -> float:
    if abs(target - current) <= max_step:
        return target
    return current + max_step if target > current else current - max_step
