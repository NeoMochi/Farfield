"""The career: company, fleet, job offers, the active job and results.

One `Career` lives for the whole app. The hub calls `update()` with every
flight data update; the API calls the rest.

Saved to `saves/career.json` (in the project folder, ignored by git) after
every change, so money, reputation and an active job survive a restart.
The full career save (aircraft position, condition and so on) comes in
milestone 3.
"""

from __future__ import annotations

import json
import logging
import os
import random
import time
from pathlib import Path

from pydantic import BaseModel, ValidationError

from ..models import ActiveJob, Aircraft, CareerState, Company, FlightData, Job, JobResult, MapPlace
from .aircraft import TYPES, AircraftType
from .generator import JobGenerator
from .geo import distance_nm
from .region import CORNWALL, Region
from .tracker import JobTracker, Outcome

log = logging.getLogger("farfield.career")

DEFAULT_SAVE = Path(__file__).resolve().parents[4] / "saves" / "career.json"
OFFER_COUNT = 8
HISTORY_MAX = 50
CANCEL_FEE = 0.2  # share of the pay you owe if you cancel after take-off

BONUS = {"Butter": 0.10, "Smooth": 0.05, "Firm": 0.0, "Hard": -0.10, "Very hard": -0.25}
REP = {"Butter": 1, "Smooth": 1, "Firm": 0, "Hard": -1, "Very hard": -2}


class SaveData(BaseModel):
    version: int = 1
    region: str = CORNWALL.id
    company: Company
    fleet: list[Aircraft]
    offers: list[Job] = []
    active: ActiveJob | None = None
    last_result: JobResult | None = None
    history: list[JobResult] = []


class CareerError(Exception):
    """Something the player asked for can't be done (shown to them as is)."""


def make_aircraft(t: AircraftType, region: Region, ac_id: str = "ac-1", registration: str = "G-FRFD") -> Aircraft:
    base = region.base
    return Aircraft(
        id=ac_id,
        type_id=t.id,
        registration=registration,
        type_name=t.name,
        category=t.category,
        fuel_kg=round(t.fuel_max_kg * 0.76, 1),
        fuel_max_kg=t.fuel_max_kg,
        hours=412.7,
        xplane_path=f"Aircraft/{t.xplane_folder}",
        location_icao=base.icao,
        location_name=base.label,
        equipment=list(t.equipment),
        seats=t.seats,
        payload_kg=t.payload_kg,
        cruise_kt=t.cruise_kt,
    )


def new_save(region: Region = CORNWALL, type_id: str = "r22") -> SaveData:
    base = region.base
    company = Company(
        name="Farfield Airwork",
        balance_gbp=18450,
        base_icao=base.icao,
        base_name=base.short,
        hangar_size=1,
        reputation=3,
    )
    return SaveData(region=region.id, company=company, fleet=[make_aircraft(TYPES[type_id], region)])


class Career:
    def __init__(self, save_path: Path | None = None, region: Region = CORNWALL, seed: int | None = None) -> None:
        env = os.environ.get("FARFIELD_SAVE")
        self.path = Path(env) if env and save_path is None else (save_path or DEFAULT_SAVE)
        self.region = region
        self.rng = random.Random(seed)
        self.gen = JobGenerator(region, self.rng)
        self.rev = 1
        self.data = self._load()
        self.tracker: JobTracker | None = None
        if self.data.active:
            self.tracker = JobTracker(self.data.active, self.aircraft_type)
        if not self.data.offers:
            self._new_offers()
            self._save()

    # ----------------------------------------------------------- basics

    @property
    def aircraft(self) -> Aircraft:
        return self.data.fleet[0]

    @property
    def aircraft_type(self) -> AircraftType:
        return TYPES[self.aircraft.type_id]

    @property
    def active(self) -> ActiveJob | None:
        return self.data.active

    def view(self) -> CareerState:
        d = self.data
        return CareerState(
            company=d.company,
            fleet=d.fleet,
            offers=d.offers,
            active=d.active,
            last_result=d.last_result,
            history=d.history,
            region=self.region.name,
            places=self._places(),
        )

    def _places(self) -> list[MapPlace]:
        out = [
            MapPlace(id=a.icao, name=a.label, kind="heliport" if a.heliport_only else "airport", lat=a.lat, lon=a.lon,
                     note=", ".join(f"{r.ident} {r.length_m} m {r.surface}" for r in a.runways) or "Helipad")
            for a in self.region.airports
        ]
        out += [MapPlace(id=lm.id, name=lm.name, kind="landmark", lat=lm.lat, lon=lm.lon) for lm in self.region.landmarks]
        return out

    def _changed(self) -> None:
        self.rev += 1
        self._save()

    # ---------------------------------------------------------- actions

    def refresh_offers(self) -> None:
        self._new_offers()
        self._changed()

    def _new_offers(self) -> None:
        self.data.offers = self.gen.offers(self.aircraft_type, self.aircraft.location_icao, OFFER_COUNT)

    def accept(self, job_id: str) -> ActiveJob:
        if self.data.active:
            raise CareerError("You already have a job on. Finish or cancel it first.")
        job = next((j for j in self.data.offers if j.id == job_id), None)
        if job is None:
            raise CareerError("That offer isn't available any more.")
        if self.aircraft.category not in job.required_category:
            raise CareerError(f"{self.aircraft.registration} can't fly this job.")
        if job.origin_icao != self.aircraft.location_icao:
            raise CareerError(f"This job starts at {job.origin_icao}, but {self.aircraft.registration} is at {self.aircraft.location_icao}.")
        self.data.offers = [j for j in self.data.offers if j.id != job_id]
        self.data.active = ActiveJob(job=job, accepted_at=time.time(), message=f"Start at {job.legs[0].name}.")
        self.tracker = JobTracker(self.data.active, self.aircraft_type)
        self.data.last_result = None
        self._changed()
        return self.data.active

    def cancel(self, flight: FlightData | None = None) -> JobResult | None:
        a = self.data.active
        if a is None:
            raise CareerError("There's no job to cancel.")
        result = None
        if a.stage == "preflight":
            # Nothing flown yet: no charge, and the offer goes back on the board.
            self.data.offers.insert(0, a.job)
        else:
            result = self._settle(a, Outcome("cancelled", "You cancelled the job after take-off."), flight)
        self.data.active = None
        self.tracker = None
        self._changed()
        return result

    def dismiss_result(self) -> None:
        self.data.last_result = None
        self._changed()

    def set_aircraft_type(self, type_id: str) -> None:
        """Milestone 2 stand-in for the fleet: swap which default aircraft you own."""
        if type_id not in TYPES:
            raise CareerError(f"Unknown aircraft type {type_id!r}.")
        if self.data.active:
            raise CareerError("Finish or cancel the active job before changing aircraft.")
        old = self.aircraft
        new = make_aircraft(TYPES[type_id], self.region, old.id, old.registration)
        new.hours = old.hours
        new.location_icao, new.location_name = old.location_icao, old.location_name
        if not TYPES[type_id].can_use(self.region.airport(old.location_icao)):
            base = self.region.base
            new.location_icao, new.location_name = base.icao, base.label
        self.data.fleet[0] = new
        self._new_offers()
        self._changed()

    def reset(self, type_id: str | None = None) -> None:
        self.data = new_save(self.region, type_id or self.aircraft.type_id)
        self.tracker = None
        self._new_offers()
        self._changed()

    # ------------------------------------------------------- live updates

    def update(self, flight: FlightData | None, dt: float) -> None:
        if self.tracker is None or self.data.active is None:
            return
        a = self.data.active
        before = (a.stage, a.next_leg)
        outcome = self.tracker.update(flight, dt)
        if outcome:
            self.data.last_result = self._settle(a, outcome, flight)
            self.data.active = None
            self.tracker = None
            self._new_offers()
            self._changed()
        elif (a.stage, a.next_leg) != before:
            self._changed()

    # -------------------------------------------------------------- money

    def _settle(self, a: ActiveJob, outcome: Outcome, flight: FlightData | None) -> JobResult:
        job = a.job
        t = self.aircraft_type
        hours = a.flight_time_s / 3600.0
        fuel_now = flight.fuel_kg if flight else None
        if a.fuel_start_kg is not None and fuel_now is not None and 0 <= a.fuel_start_kg - fuel_now < t.fuel_max_kg:
            fuel_used = a.fuel_start_kg - fuel_now
        else:
            fuel_used = hours * t.burn_kg_h  # refuelled mid-job, or no fuel reading: estimate it
        cost_lines: list[tuple[str, float]] = [
            ("Fuel", round(fuel_used * t.fuel_gbp_per_kg, 2)),
            ("Running costs", round(hours * t.running_gbp_h, 2)),
        ]
        landed_at = {ld.place for ld in a.landings if ld.place}
        fees = sum(self.region.airport(leg.icao).landing_fee_gbp for leg in job.legs[1:]
                   if leg.kind == "land" and leg.icao and leg.name in landed_at)
        if fees:
            cost_lines.append(("Landing fees", round(fees, 2)))

        last = a.landings[-1] if a.landings else None
        rep = 0
        bonus = 0.0
        pay = 0.0
        reason = outcome.reason
        if outcome.result == "completed":
            pay = job.pay_gbp
            rating = last.rating if last else "Firm"
            bonus = pay * BONUS.get(rating, 0.0)
            rep = 1 + REP.get(rating, 0)
            late = a.flight_time_s / 60.0 > job.flight_time_min * 1.5 + 5
            if late:
                bonus -= pay * 0.10
                rep -= 1
                reason = "Over half as long again as planned: the client knocked 10% off."
            self.data.company.jobs_done += 1
        elif outcome.result == "cancelled":
            fee = round(job.pay_gbp * CANCEL_FEE)
            cost_lines.append(("Cancellation fee", fee))
            rep = -1
        else:
            rep = -2
        costs = sum(v for _, v in cost_lines)
        net = pay + bonus - costs
        c = self.data.company
        c.balance_gbp = round(c.balance_gbp + net, 2)
        c.reputation = max(0, c.reputation + rep)

        ac = self.aircraft
        ac.hours = round(ac.hours + hours, 1)
        if fuel_now is not None:
            ac.fuel_kg = round(max(0.0, min(ac.fuel_max_kg, fuel_now)), 1)
        where = self._parked_at(job, outcome, flight)
        ac.location_icao, ac.location_name = where.icao, where.label

        result = JobResult(
            job_id=job.id,
            title=job.title,
            client=job.client,
            outcome=outcome.result,  # type: ignore[arg-type]
            reason=reason,
            pay_gbp=pay,
            bonus_gbp=round(bonus, 2),
            costs_gbp=round(costs, 2),
            cost_lines=cost_lines,
            net_gbp=round(net, 2),
            reputation_change=rep,
            flight_time_min=round(a.flight_time_s / 60.0, 1),
            estimated_time_min=job.flight_time_min,
            fuel_used_kg=round(fuel_used, 1),
            landing_vs_fpm=last.vs_fpm if last else None,
            landing_rating=last.rating if last else None,
            finished_at=time.time(),
        )
        self.data.history.insert(0, result)
        del self.data.history[HISTORY_MAX:]
        return result

    def _parked_at(self, job: Job, outcome: Outcome, flight: FlightData | None):
        if outcome.result == "completed" and job.destination_icao:
            return self.region.airport(job.destination_icao)
        # Otherwise: the nearest airport this aircraft can use (it gets
        # brought there). Moving aircraft properly comes in milestone 3.
        t = self.aircraft_type
        if flight and flight.latitude is not None and flight.longitude is not None:
            usable = [a for a in self.region.airports if t.can_use(a)]
            return min(usable, key=lambda a: distance_nm(flight.latitude, flight.longitude, a.lat, a.lon))  # type: ignore[arg-type]
        return self.region.airport(job.origin_icao)

    # -------------------------------------------------------- save / load

    def _load(self) -> SaveData:
        if self.path.exists():
            try:
                data = SaveData.model_validate(json.loads(self.path.read_text()))
                if data.fleet and data.fleet[0].type_id in TYPES:
                    return data
            except (OSError, ValueError, ValidationError) as e:
                log.warning("Couldn't read the career save %s (%s); starting a new career", self.path, e)
        return new_save(self.region)

    def _save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(self.data.model_dump_json(indent=2))
            tmp.replace(self.path)
        except OSError as e:
            log.warning("Couldn't save the career to %s: %s", self.path, e)
