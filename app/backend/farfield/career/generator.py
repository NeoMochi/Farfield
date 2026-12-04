"""Job generator for the starter job types: sightseeing, survey/photo,
passenger charter and light cargo.

Jobs are generated for one aircraft at the airport where it's parked, so
everything offered can actually be flown with it: helicopters get heliports
and landmarks, planes only get airports with a long enough runway.
"""

from __future__ import annotations

import random

from ..models import Job, Leg
from .aircraft import AircraftType
from .geo import distance_nm, route_nm
from .region import Airport, Landmark, Region

STARTUP_MIN = 4.0  # start-up, taxi and take-off
LANDING_MIN = 5.0  # approach and landing, per landing
ORBIT_MIN = 1.5  # per sightseeing orbit

TYPE_ORDER = ("sightseeing", "survey", "charter", "cargo")


# --------------------------------------------------------------- estimates


def estimate(legs: list[Leg], ac: AircraftType, region: Region) -> dict[str, float]:
    """Distance, time, fuel and costs for flying the legs in this aircraft."""
    dist = route_nm([(leg.lat, leg.lon) for leg in legs])
    landings = sum(1 for leg in legs[1:] if leg.kind == "land")
    orbits = sum(1 for leg in legs if "orbit" in leg.action.lower())
    minutes = dist / ac.cruise_kt * 60.0 + STARTUP_MIN + LANDING_MIN * landings + ORBIT_MIN * orbits
    fuel = minutes / 60.0 * ac.burn_kg_h
    fees = sum(region.airport(leg.icao).landing_fee_gbp for leg in legs[1:] if leg.kind == "land" and leg.icao)
    costs = fuel * ac.fuel_gbp_per_kg + minutes / 60.0 * ac.running_gbp_h + fees
    return {"distance_nm": dist, "minutes": minutes, "fuel_kg": fuel, "costs_gbp": costs, "fees_gbp": fees}


def _round5(x: float) -> float:
    return float(max(5, int(round(x / 5.0)) * 5))


# ------------------------------------------------------------------ legs


def airport_leg(a: Airport, action: str, kind: str = "land") -> Leg:
    radius = 0.4 if a.heliport_only else 1.5
    if kind == "depart":
        radius = 0.4 if a.heliport_only else 1.5
    return Leg(name=a.label, lat=a.lat, lon=a.lon, action=action, kind=kind, radius_nm=radius, icao=a.icao)  # type: ignore[arg-type]


def landmark_leg(lm: Landmark, action: str, radius: float = 0.8) -> Leg:
    return Leg(name=lm.name, lat=lm.lat, lon=lm.lon, action=action, kind="overfly", radius_nm=radius)


# ------------------------------------------------------------- generator


class JobGenerator:
    def __init__(self, region: Region, rng: random.Random | None = None) -> None:
        self.region = region
        self.rng = rng or random.Random()

    def offers(self, ac: AircraftType, origin_icao: str, count: int = 8) -> list[Job]:
        """A fresh board of job offers from `origin_icao` for this aircraft type."""
        origin = self.region.airport(origin_icao)
        jobs: list[Job] = []
        seen: set[tuple] = set()

        def key(j: Job) -> tuple:
            return (j.type, tuple(leg.name for leg in j.legs))

        makers = {
            "sightseeing": self._sightseeing,
            "survey": self._survey,
            "charter": self._charter,
            "cargo": self._cargo,
        }
        # Away from base: always offer a way home.
        if origin.icao != self.region.base_icao:
            job = self.rng.choice((self._charter, self._cargo))(ac, origin, to=self.region.base)
            if job:
                jobs.append(job)
                seen.add(key(job))
        attempts = 0
        while len(jobs) < count and attempts < count * 12:
            attempts += 1
            kind = TYPE_ORDER[(len(jobs) + attempts) % len(TYPE_ORDER)] if attempts < count else self.rng.choice(TYPE_ORDER)
            job = makers[kind](ac, origin)
            if job and key(job) not in seen and job.distance_nm <= ac.range_nm():
                seen.add(key(job))
                jobs.append(job)
        return jobs

    # ---------------------------------------------------------- helpers

    def _id(self) -> str:
        return "job-" + "".join(self.rng.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(8))

    def _client(self, kind: str) -> tuple[str, str]:
        c = self.rng.choice([c for c in self.region.clients if kind in c.job_types])
        return c.name, c.town

    def _pay(self, base: float, per_hour: float, minutes: float, extra: float = 0.0) -> float:
        spread = self.rng.uniform(0.9, 1.12)
        return _round5((base + per_hour * minutes / 60.0 + extra) * spread)

    def _make(self, ac: AircraftType, kind: str, title: str, brief: str, tags: list[str], legs: list[Leg],
              payload: str, pax: int, cargo_kg: float, pay_fn) -> Job:
        est = estimate(legs, ac, self.region)
        client, town = self._client(kind)
        pay = pay_fn(est["minutes"])
        dest = next((leg.icao for leg in reversed(legs) if leg.kind == "land" and leg.icao), legs[0].icao)
        return Job(
            id=self._id(),
            type=kind,  # type: ignore[arg-type]
            title=title,
            client=client,
            client_location=town,
            tags=tags,
            brief=brief,
            payload=payload,
            pax=pax,
            cargo_kg=cargo_kg,
            pay_gbp=pay,
            estimated_costs_gbp=round(est["costs_gbp"]),
            estimated_fuel_kg=round(est["fuel_kg"], 1),
            distance_nm=round(est["distance_nm"], 1),
            flight_time_min=round(est["minutes"]),
            legs=legs,
            required_equipment=[],
            required_category=[ac.category],
            origin_icao=legs[0].icao or "",
            destination_icao=dest or "",
        )

    def _pax(self, ac: AircraftType) -> int:
        return self.rng.randint(1, max(1, ac.seats))

    @staticmethod
    def _pax_text(n: int) -> str:
        return "1 passenger" if n == 1 else f"{n} passengers"

    # ------------------------------------------------------------ types

    def _sightseeing(self, ac: AircraftType, origin: Airport, to: Airport | None = None) -> Job | None:
        reach = 22.0 if ac.is_heli else 32.0
        near = [lm for lm in self.region.landmarks if "sight" in lm.tags and distance_nm(origin.lat, origin.lon, lm.lat, lm.lon) <= reach]
        if not near:
            return None
        picks = self.rng.sample(near, k=min(len(near), self.rng.randint(1, 3)))
        # Visit in a sensible order: nearest first, then nearest to that.
        route: list[Landmark] = []
        here = (origin.lat, origin.lon)
        while picks:
            nxt = min(picks, key=lambda lm: distance_nm(*here, lm.lat, lm.lon))
            route.append(nxt)
            picks.remove(nxt)
            here = (nxt.lat, nxt.lon)
        pax = self._pax(ac)
        orbit = "Orbit once, slowly" if ac.is_heli else "Orbit once"
        legs = [airport_leg(origin, "Depart", "depart")]
        legs += [landmark_leg(lm, orbit) for lm in route]
        legs.append(airport_leg(origin, "Land"))
        names = [lm.name for lm in route]
        if len(names) == 1:
            title = self.rng.choice(("Sightseeing over {0}", "Sunset tour over {0}", "Photo flight to {0}")).format(names[0])
        else:
            title = f"Coastal tour: {', '.join(names[:-1])} and {names[-1]}"
        party = "A couple" if pax == 2 else ("A family" if pax >= 3 else "One passenger")
        brief = f"{party} celebrating something special. Keep it smooth, and give them a slow orbit at each stop for photos. Back to {origin.short}."
        return self._make(ac, "sightseeing", title, brief, ["SIGHTSEEING"], legs, self._pax_text(pax), pax, 0,
                          lambda m: self._pay(70, 360 * (1 + 0.3 * (pax - 1)), m))

    def _survey(self, ac: AircraftType, origin: Airport, to: Airport | None = None) -> Job | None:
        runs = [r for r in self.region.survey_runs if distance_nm(origin.lat, origin.lon, self.region.landmark(r[0]).lat, self.region.landmark(r[0]).lon) <= 40]
        if not runs:
            return None
        run = [self.region.landmark(i) for i in self.rng.choice(runs)]
        if self.rng.random() < 0.5:
            run.reverse()
        # Start from whichever end is nearer.
        if distance_nm(origin.lat, origin.lon, run[-1].lat, run[-1].lon) < distance_nm(origin.lat, origin.lon, run[0].lat, run[0].lon):
            run.reverse()
        height = 500 if ac.is_heli else 1000
        legs = [airport_leg(origin, "Depart", "depart")]
        for i, lm in enumerate(run):
            action = "Start survey run" if i == 0 else ("End survey run" if i == len(run) - 1 else f"Hold {height} ft")
            legs.append(landmark_leg(lm, action, radius=0.7))
        legs.append(airport_leg(origin, "Land"))
        what = self.rng.choice(("Erosion imagery", "Cliff-path photos", "Coastline survey", "Seal colony count"))
        title = f"{what}, {run[0].name} to {run[-1].name}"
        brief = (f"Fly the coast at about {height} ft so the camera gets a steady strip from {run[0].name} "
                 f"to {run[-1].name}, then come back to {origin.short}.")
        tags = ["SURVEY"] if "survey" in what.lower() or "count" in what.lower() else ["PHOTO"]
        return self._make(ac, "survey", title, brief, tags, legs, "Camera operator", 1, 0,
                          lambda m: self._pay(90, 420, m))

    def _destinations(self, ac: AircraftType, origin: Airport) -> list[Airport]:
        return [a for a in self.region.airports if a.icao != origin.icao and ac.can_use(a)
                and distance_nm(origin.lat, origin.lon, a.lat, a.lon) <= ac.range_nm()]

    def _charter(self, ac: AircraftType, origin: Airport, to: Airport | None = None) -> Job | None:
        dests = [to] if to else self._destinations(ac, origin)
        if not dests:
            return None
        dest = self.rng.choice(dests)
        pax = self._pax(ac)
        legs = [airport_leg(origin, "Depart", "depart"), airport_leg(dest, "Drop off passengers")]
        why = self.rng.choice(("a wedding party", "a hotel guest", "a business meeting", "a surf trip", "a family visit"))
        title = f"Charter to {dest.short} for {why}"
        brief = f"{self._pax_text(pax).capitalize()} from {origin.short} to {dest.short}. One way: the aircraft stays at {dest.short} afterwards."
        return self._make(ac, "charter", title, brief, ["CHARTER"], legs, self._pax_text(pax), pax, 0,
                          lambda m: self._pay(50, 330 * (1 + 0.3 * (pax - 1)), m))

    def _cargo(self, ac: AircraftType, origin: Airport, to: Airport | None = None) -> Job | None:
        dests = [to] if to else self._destinations(ac, origin)
        if not dests:
            return None
        dest = self.rng.choice(dests)
        kg = float(self.rng.randint(2, max(3, int(ac.payload_kg * 0.8) // 5)) * 5)
        what = self.rng.choice(("medical supplies", "boat engine parts", "fresh fish", "newspapers", "hotel linen", "a spare pump"))
        legs = [airport_leg(origin, "Depart", "depart"), airport_leg(dest, "Deliver cargo")]
        urgent = what in ("medical supplies", "a spare pump")
        title = f"{what[0].upper()}{what[1:]} to {dest.short}"
        brief = f"{kg:.0f} kg of {what} from {origin.short} to {dest.short}. One way: the aircraft stays at {dest.short} afterwards."
        tags = ["CARGO", "URGENT"] if urgent else ["CARGO"]
        return self._make(ac, "cargo", title, brief, tags, legs, f"{kg:.0f} kg cargo", 0, kg,
                          lambda m: self._pay(40, 300 * (1.25 if urgent else 1.0), m, extra=kg * 0.6))
