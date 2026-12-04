"""Job generation, job tracking, money and reputation, and the fake sim flying jobs."""

import random

import pytest

from farfield.career.aircraft import TYPES, check_loaded, identify
from farfield.career.career import Career
from farfield.career.generator import JobGenerator
from farfield.career.geo import distance_nm
from farfield.career.region import CORNWALL
from farfield.career.tracker import landing_rating
from farfield.fakesim import FakeSim
from farfield.models import FlightData

EGHQ = CORNWALL.airport("EGHQ")


def career(tmp_path, type_id="r22", seed=1) -> Career:
    c = Career(save_path=tmp_path / "career.json", seed=seed)
    if type_id != "r22":
        c.set_aircraft_type(type_id)
    return c


def flight(lat=EGHQ.lat, lon=EGHQ.lon, on_ground=True, agl=0.0, gs=0.0, fuel=60.0, icao="R22",
           path="Aircraft/Laminar Research/Robinson R22 Beta II/R22.acf", paused=False) -> FlightData:
    return FlightData(latitude=lat, longitude=lon, on_ground=on_ground, altitude_agl_ft=agl, groundspeed_kt=gs,
                      fuel_kg=fuel, aircraft_icao=icao, aircraft_name="Robinson R22 Beta II", aircraft_path=path,
                      engines_running=True, paused=paused)


# ------------------------------------------------------------------ generator


@pytest.mark.parametrize("type_id", ["r22", "c172"])
@pytest.mark.parametrize("origin", ["EGHQ", "EGHE", "EGHC"])
def test_offers_fit_the_aircraft(type_id, origin):
    t = TYPES[type_id]
    gen = JobGenerator(CORNWALL, random.Random(7))
    offers = gen.offers(t, origin, 8)
    assert len(offers) >= 6
    assert len({o.id for o in offers}) == len(offers)
    for job in offers:
        assert job.legs[0].icao == origin and job.legs[0].kind == "depart"
        assert job.legs[-1].kind == "land"
        assert job.pay_gbp > job.estimated_costs_gbp > 0
        assert job.distance_nm <= t.range_nm()
        assert job.pax <= t.seats and job.cargo_kg <= t.payload_kg
        for leg in job.legs[1:]:
            if leg.kind == "land":
                assert t.can_use(CORNWALL.airport(leg.icao))
    if origin != "EGHQ":
        assert any(j.destination_icao == "EGHQ" for j in offers), "away from base there's always a way home"


def test_planes_skip_heliports_and_short_strips():
    c172 = TYPES["c172"]
    assert not c172.can_use(CORNWALL.airport("EGHT"))  # Tresco heliport
    assert not c172.can_use(CORNWALL.airport("EGHY"))  # Truro, 540 m grass
    assert c172.can_use(CORNWALL.airport("EGLA"))  # Bodmin, 610 m grass
    assert TYPES["r22"].can_use(CORNWALL.airport("EGHT"))


# ----------------------------------------------------------- aircraft check


def test_identify_loaded_aircraft():
    assert identify(flight()).id == "r22"
    c172 = flight(icao="C172", path="Aircraft/Laminar Research/Cessna 172 SP/Cessna_172SP.acf")
    g1000 = flight(icao="C172", path="Aircraft/Laminar Research/Cessna 172 SP/Cessna_172SP_G1000.acf")
    assert identify(c172).id == "c172" and identify(g1000).id == "c172_g1000"
    assert identify(flight(icao="B738")) is None
    assert check_loaded(TYPES["r22"], flight()) == (True, None)
    ok, warn = check_loaded(TYPES["r22"], c172)
    assert not ok and "Load the Robinson R22" in warn
    ok, warn = check_loaded(TYPES["c172_g1000"], c172)
    assert ok and warn  # other C172 variant: allowed, with a note


def test_landing_ratings():
    assert landing_rating(80) == "Butter"
    assert landing_rating(200) == "Smooth"
    assert landing_rating(350) == "Firm"
    assert landing_rating(500) == "Hard"
    assert landing_rating(700) == "Very hard"


# ------------------------------------------------------------------- tracking


def accept_cargo(c: Career):
    """Accept a one-way job (cargo or charter) from Newquay."""
    job = next(j for j in c.data.offers if j.type in ("cargo", "charter"))
    c.accept(job.id)
    return job


def fly_straight(c: Career, frm, to, agl=700.0, gs=80.0, steps=60, fuel=60.0):
    for i in range(1, steps + 1):
        f = i / steps
        c.update(flight(lat=frm[0] + (to[0] - frm[0]) * f, lon=frm[1] + (to[1] - frm[1]) * f, on_ground=False, agl=agl, gs=gs, fuel=fuel), 30.0)


def touch_down(c: Career, at, vs_fpm: float, fuel=50.0):
    """Descend the last 50 ft at vs_fpm in 0.1 s steps, then stop."""
    agl = 50.0
    while agl > 0:
        c.update(flight(lat=at[0], lon=at[1], on_ground=False, agl=agl, gs=40.0, fuel=fuel), 0.1)
        agl -= vs_fpm / 60.0 * 0.1
    c.update(flight(lat=at[0], lon=at[1], on_ground=True, agl=0.0, gs=20.0, fuel=fuel), 0.1)
    c.update(flight(lat=at[0], lon=at[1], on_ground=True, agl=0.0, gs=0.0, fuel=fuel), 0.1)


def test_job_needs_the_right_aircraft_at_the_start(tmp_path):
    c = career(tmp_path)
    accept_cargo(c)
    c.update(flight(icao="C172", path="x/Cessna_172SP.acf"), 0.1)
    assert c.active.stage == "preflight" and "Load the Robinson R22" in c.active.message
    c.update(flight(lat=50.0, lon=-5.0), 0.1)
    assert "nm away" in c.active.message
    # Taking off from the wrong place doesn't start it
    c.update(flight(lat=50.0, lon=-5.0, on_ground=False, agl=50), 0.1)
    assert c.active.stage == "preflight"
    c.update(flight(), 0.1)
    assert "Ready at Newquay" in c.active.message
    c.update(flight(on_ground=False, agl=20), 0.1)
    assert c.active.stage == "flying"


def test_complete_a_job_pays_and_moves_the_aircraft(tmp_path):
    c = career(tmp_path)
    job = accept_cargo(c)
    dest = CORNWALL.airport(job.destination_icao)
    balance, rep = c.data.company.balance_gbp, c.data.company.reputation
    c.update(flight(fuel=60), 0.1)
    c.update(flight(on_ground=False, agl=20, fuel=60), 0.1)
    fly_straight(c, (EGHQ.lat, EGHQ.lon), (dest.lat, dest.lon), steps=int(job.flight_time_min * 2))
    assert c.active.stage == "flying"
    touch_down(c, (dest.lat, dest.lon), vs_fpm=100, fuel=50)
    assert c.active is None
    r = c.data.last_result
    assert r.outcome == "completed" and r.landing_rating == "Butter"
    assert 90 <= r.landing_vs_fpm <= 110
    assert r.fuel_used_kg == pytest.approx(10.0)
    assert r.pay_gbp == job.pay_gbp and r.bonus_gbp == pytest.approx(job.pay_gbp * 0.10)
    assert c.data.company.balance_gbp == pytest.approx(balance + r.net_gbp)
    assert r.net_gbp == pytest.approx(r.pay_gbp + r.bonus_gbp - r.costs_gbp)
    assert c.data.company.reputation == rep + 2
    assert c.aircraft.location_icao == dest.icao
    assert c.data.company.jobs_done == 1
    # New offers start where the aircraft now is
    assert all(o.origin_icao == dest.icao for o in c.data.offers)
    # Saved, and loaded again
    again = Career(save_path=tmp_path / "career.json")
    assert again.data.company.balance_gbp == c.data.company.balance_gbp
    assert again.aircraft.location_icao == dest.icao
    assert again.data.last_result.job_id == job.id


def test_overfly_legs_tick_off_in_order(tmp_path):
    c = career(tmp_path)
    job = next(j for j in c.data.offers if j.type in ("survey", "sightseeing"))
    c.accept(job.id)
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20), 0.1)
    here = (EGHQ.lat, EGHQ.lon)
    for i, leg in enumerate(job.legs[1:-1], start=1):
        assert c.active.next_leg == i
        fly_straight(c, here, (leg.lat, leg.lon), steps=20)
        here = (leg.lat, leg.lon)
    assert c.active.next_leg == len(job.legs) - 1
    assert "Newquay" in c.active.message


def test_landing_away_from_a_leg_is_noted_not_counted(tmp_path):
    c = career(tmp_path)
    job = accept_cargo(c)
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20), 0.1)
    fly_straight(c, (EGHQ.lat, EGHQ.lon), (50.30, -5.10), steps=20)
    touch_down(c, (50.30, -5.10), vs_fpm=150)  # a field somewhere
    a = c.active
    assert a.stage == "flying" and a.next_leg == 1
    assert a.landings[-1].place is None and a.landings[-1].rating == "Smooth"


def test_very_hard_landing_fails_the_job(tmp_path):
    c = career(tmp_path)
    job = accept_cargo(c)
    dest = CORNWALL.airport(job.destination_icao)
    balance, rep = c.data.company.balance_gbp, c.data.company.reputation
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20), 0.1)
    fly_straight(c, (EGHQ.lat, EGHQ.lon), (dest.lat, dest.lon), steps=30)
    touch_down(c, (dest.lat, dest.lon), vs_fpm=1200)
    r = c.data.last_result
    assert r.outcome == "failed" and "1200 ft/min" in r.reason.replace(",", "")
    assert r.pay_gbp == 0 and c.data.company.balance_gbp < balance
    assert c.data.company.reputation == rep - 2


def test_jumping_position_fails_the_job(tmp_path):
    c = career(tmp_path)
    accept_cargo(c)
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20, gs=60), 0.1)
    c.update(flight(lat=51.5, lon=-0.1, on_ground=False, agl=20, gs=60), 0.1)
    assert c.data.last_result.outcome == "failed"
    assert "jumped" in c.data.last_result.reason


def test_changing_aircraft_mid_job_fails_it(tmp_path):
    c = career(tmp_path)
    accept_cargo(c)
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20), 0.1)
    c.update(flight(on_ground=False, agl=20, path="Aircraft/Other/Other.acf"), 0.1)
    assert c.data.last_result.outcome == "failed"


def test_pause_stops_the_clock(tmp_path):
    c = career(tmp_path)
    accept_cargo(c)
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20), 1.0)
    t = c.active.flight_time_s
    for _ in range(10):
        c.update(flight(on_ground=False, agl=20, paused=True), 1.0)
    assert c.active.flight_time_s == t
    assert c.active.message == "Sim paused."


def test_cancel_after_take_off_costs_a_fee(tmp_path):
    c = career(tmp_path)
    job = accept_cargo(c)
    balance, rep = c.data.company.balance_gbp, c.data.company.reputation
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20), 60.0)
    r = c.cancel(flight(on_ground=False, agl=20))
    assert r.outcome == "cancelled"
    assert ("Cancellation fee", round(job.pay_gbp * 0.2)) in [tuple(x) for x in r.cost_lines]
    assert c.data.company.balance_gbp < balance - job.pay_gbp * 0.2 + 1
    assert c.data.company.reputation == rep - 1
    assert c.active is None


def test_active_job_survives_a_restart(tmp_path):
    c = career(tmp_path)
    job = accept_cargo(c)
    c.update(flight(), 0.1)
    c.update(flight(on_ground=False, agl=20), 0.1)
    again = Career(save_path=tmp_path / "career.json")
    assert again.active.job.id == job.id and again.active.stage == "flying"
    dest = CORNWALL.airport(job.destination_icao)
    touch_down(again, (dest.lat, dest.lon), vs_fpm=200)
    assert again.data.last_result.outcome == "completed"


# ------------------------------------------------------------- fake sim e2e


@pytest.mark.parametrize("type_id", ["r22", "c172", "c172_g1000"])
def test_fake_sim_flies_every_offer_end_to_end(tmp_path, type_id):
    c = career(tmp_path, type_id)
    offers = list(c.data.offers)
    assert offers
    for job in offers:
        c.reset(type_id)
        c.data.offers = [job]
        c.accept(job.id)
        sim = FakeSim(time_scale=20)  # the emulator's fastest speed: 2 sim seconds a step
        sim.fly_route(job.legs, TYPES[type_id])
        for _ in range(10000):
            sim.step(0.1)
            c.update(sim.flight(), 2.0)
            if c.active is None:
                break
        r = c.data.last_result
        assert r is not None and r.outcome == "completed", (job.title, c.active and c.active.message)
        assert r.net_gbp > 0
        assert r.landing_rating in ("Butter", "Smooth")
        last = job.legs[-1]
        f = sim.flight()
        assert distance_nm(f.latitude, f.longitude, last.lat, last.lon) <= last.radius_nm
