from farfield.fakesim import BASE_LAT, BASE_LON, FakeSim


def run(sim: FakeSim, seconds: float, dt: float = 0.1):
    seen = []
    for _ in range(int(seconds / dt)):
        sim.step(dt)
        f = sim.flight()
        seen.append((sim.phase, f))
    return seen


def test_scripted_flight_starts_flies_and_lands():
    sim = FakeSim()
    f = sim.flight()
    assert f.on_ground and not f.engines_running
    assert f.aircraft_icao == "R22"
    seen = run(sim, 400)
    phases = [p for p, _ in seen]
    assert "startup" in phases and "flying" in phases and "landed" in phases
    max_agl = max(f.altitude_agl_ft for _, f in seen)
    assert 600 < max_agl < 800
    assert max(f.groundspeed_kt for _, f in seen) > 60
    # landed back at base
    landed = next(f for p, f in seen if p == "landed")
    assert landed.on_ground
    assert abs(landed.latitude - BASE_LAT) < 1e-6 and abs(landed.longitude - BASE_LON) < 1e-6


def test_pause_freezes_and_time_scale_speeds_up():
    sim = FakeSim(paused=True)
    run(sim, 30)
    assert sim.t == 0
    fast = FakeSim(time_scale=10)
    run(fast, 3)
    assert fast.phase == "flying"


def test_jump_to_cruise():
    sim = FakeSim()
    sim.jump("cruise")
    f = sim.flight()
    assert not f.on_ground and f.engines_running and f.altitude_agl_ft > 600


def test_manual_mode_climbs_and_turns():
    sim = FakeSim()
    sim.set_mode("manual")
    sim.engine_on_manual = True
    sim.target_agl_ft = 500
    sim.target_speed_kt = 60
    sim.target_heading = 90
    run(sim, 60)
    f = sim.flight()
    assert f.altitude_agl_ft == 500 and round(f.groundspeed_kt) == 60
    assert abs(f.heading_mag_deg - 90) < 0.5
    # engine off → it comes back down
    sim.engine_on_manual = False
    run(sim, 60)
    assert sim.flight().on_ground
