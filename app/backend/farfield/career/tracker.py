"""Tracks an accepted job while it's flown, from live flight data.

Feed it every flight data update with `update(flight, dt)`. `dt` is sim
seconds since the last update (0 while paused). It works the same for X-Plane
and the fake sim.

Stages:
- preflight: waiting for the right aircraft, on the ground at the start
- flying:    took off; ticking off legs in order
- done / failed

A leg is ticked off when you're within its radius: airborne for "overfly"
legs, on the ground and slowed to a walk for "land" legs. Touchdown vertical
speed is worked out from height above ground in the second before touchdown.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from ..models import ActiveJob, FlightData, Landing
from .aircraft import AircraftType, check_loaded
from .geo import bearing_deg, distance_nm

STOPPED_KT = 5.0  # slower than this on the ground counts as stopped
CRASH_FPM = 900.0  # touchdowns this hard end the job
VS_WINDOW_S = 1.0


def landing_rating(vs_fpm: float) -> str:
    if vs_fpm < 120:
        return "Butter"
    if vs_fpm < 240:
        return "Smooth"
    if vs_fpm < 400:
        return "Firm"
    if vs_fpm < 600:
        return "Hard"
    return "Very hard"


@dataclass
class Outcome:
    result: str  # "completed" or "failed"
    reason: str = ""


@dataclass
class JobTracker:
    active: ActiveJob
    expected: AircraftType
    _armed: bool = False  # seen on the ground at the start with the right aircraft
    _t: float = 0.0  # sim seconds since tracking began
    _agl: deque = field(default_factory=lambda: deque(maxlen=200))  # (t, agl_ft) while airborne
    _prev: FlightData | None = None
    _start_path: str | None = None

    def update(self, flight: FlightData | None, dt: float) -> Outcome | None:
        a = self.active
        if a.stage in ("done", "failed"):
            return None
        if flight is None or flight.latitude is None or flight.longitude is None:
            a.message = "Waiting for flight data from the sim."
            return None
        legs = a.job.legs
        leg = legs[min(a.next_leg, len(legs) - 1)]
        d = distance_nm(flight.latitude, flight.longitude, leg.lat, leg.lon)
        a.next_leg_distance_nm = round(d, 2)
        a.next_leg_bearing = round(bearing_deg(flight.latitude, flight.longitude, leg.lat, leg.lon))
        if flight.paused:
            a.message = "Sim paused."
            return None
        dt = max(0.0, min(dt, 5.0))
        self._t += dt
        try:
            if a.stage == "preflight":
                return self._preflight(flight)
            return self._flying(flight, dt)
        finally:
            self._prev = flight

    # ------------------------------------------------------------ preflight

    def _preflight(self, f: FlightData) -> Outcome | None:
        a = self.active
        origin = a.job.legs[0]
        ok, warn = check_loaded(self.expected, f)
        a.warnings = [warn] if (ok and warn) else []
        d0 = distance_nm(f.latitude, f.longitude, origin.lat, origin.lon)  # type: ignore[arg-type]
        at_origin = d0 <= origin.radius_nm
        if not ok:
            a.message = warn or ""
            self._armed = False
            return None
        if f.on_ground:
            if at_origin:
                self._armed = True
                a.fuel_start_kg = f.fuel_kg
                a.message = f"Ready at {origin.name}. Take off when you're ready."
            else:
                self._armed = False
                a.message = f"Start at {origin.name}: you're {d0:.1f} nm away. Set up the flight there in X-Plane."
            return None
        # Airborne
        if self._armed and d0 <= origin.radius_nm + 0.5:
            a.stage = "flying"
            a.next_leg = 1
            self._start_path = f.aircraft_path
            self._agl.clear()
            self._agl.append((self._t, f.altitude_agl_ft or 0.0))
            self._set_leg_message(f)
            return None
        a.message = f"Land at {origin.name} to start the job." if at_origin else f"Start at {origin.name}: you're {d0:.1f} nm away."
        return None

    # --------------------------------------------------------------- flying

    def _flying(self, f: FlightData, dt: float) -> Outcome | None:
        a = self.active
        a.flight_time_s += dt
        prev = self._prev

        if self._start_path and f.aircraft_path and f.aircraft_path != self._start_path:
            return self._fail("The aircraft was changed in the middle of the job.")
        if prev and prev.latitude is not None and prev.longitude is not None:
            moved = distance_nm(prev.latitude, prev.longitude, f.latitude, f.longitude)  # type: ignore[arg-type]
            limit = max(1.0, 3.0 * max(prev.groundspeed_kt or 0.0, 200.0) * dt / 3600.0 + 0.5)
            if moved > limit:
                return self._fail(f"The aircraft jumped {moved:.1f} nm (flight reloaded or moved in the sim).")

        if not f.on_ground:
            self._agl.append((self._t, f.altitude_agl_ft or 0.0))
            while self._agl and self._agl[0][0] < self._t - 3.0:
                self._agl.popleft()
        elif prev is not None and prev.on_ground is False:
            out = self._touchdown(f)
            if out:
                return out

        legs = a.job.legs
        leg = legs[a.next_leg]
        d = distance_nm(f.latitude, f.longitude, leg.lat, leg.lon)  # type: ignore[arg-type]
        reached = False
        if leg.kind == "overfly":
            reached = not f.on_ground and d <= leg.radius_nm
        elif leg.kind == "land":
            reached = bool(f.on_ground) and d <= leg.radius_nm and (f.groundspeed_kt or 0.0) < STOPPED_KT
        if reached:
            a.next_leg += 1
            if a.next_leg >= len(legs):
                a.next_leg = len(legs) - 1
                a.stage = "done"
                a.message = "Job complete."
                return Outcome("completed")
        self._set_leg_message(f)
        return None

    def _touchdown(self, f: FlightData) -> Outcome | None:
        a = self.active
        # Average sink rate over the last second, ending at this first
        # on-ground sample. Both heights include the same offset (X-Plane's
        # height above ground is measured at the centre of gravity), so it
        # cancels out.
        vs = 0.0
        samples = list(self._agl)
        if samples:
            older = [s for s in samples if s[0] <= self._t - VS_WINDOW_S]
            t0, h0 = older[-1] if older else samples[0]
            if self._t - t0 > 0.05:
                vs = max(0.0, (h0 - (f.altitude_agl_ft or 0.0)) / (self._t - t0) * 60.0)
        self._agl.clear()
        leg = a.job.legs[a.next_leg]
        place = None
        if leg.kind == "land" and distance_nm(f.latitude, f.longitude, leg.lat, leg.lon) <= leg.radius_nm:  # type: ignore[arg-type]
            place = leg.name
        a.landings.append(Landing(place=place, vs_fpm=round(vs), rating=landing_rating(vs)))
        if vs >= CRASH_FPM:
            return self._fail(f"Touched down at {vs:.0f} ft/min. The aircraft is damaged and the job is off.")
        return None

    def _fail(self, reason: str) -> Outcome:
        self.active.stage = "failed"
        self.active.message = reason
        return Outcome("failed", reason)

    def _set_leg_message(self, f: FlightData) -> None:
        a = self.active
        leg = a.job.legs[a.next_leg]
        d = distance_nm(f.latitude, f.longitude, leg.lat, leg.lon)  # type: ignore[arg-type]
        brg = bearing_deg(f.latitude, f.longitude, leg.lat, leg.lon)  # type: ignore[arg-type]
        a.next_leg_distance_nm = round(d, 2)
        a.next_leg_bearing = round(brg)
        n = len(a.job.legs) - 1
        step = f"Leg {a.next_leg} of {n}: "
        if leg.kind == "land":
            if f.on_ground and d <= leg.radius_nm:
                a.message = step + f"{leg.action} at {leg.name}. Come to a stop."
            elif f.on_ground and a.next_leg > 1 and d > leg.radius_nm and a.job.legs[a.next_leg - 1].kind == "land":
                a.message = step + f"Take off for {leg.name} when you're ready."
            else:
                a.message = step + f"{leg.action} at {leg.name}, {d:.1f} nm, bearing {brg:03.0f}° true."
        else:
            a.message = step + f"Fly to {leg.name}, {d:.1f} nm, bearing {brg:03.0f}° true. {leg.action}."
