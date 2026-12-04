from fastapi.testclient import TestClient

from farfield.career.career import Career
from farfield.hub import SimHub
from farfield.main import create_app
from farfield.settings import SettingsStore


def make_client(tmp_path):
    store = SettingsStore(path=tmp_path / "settings.json", use_env=False)
    career = Career(save_path=tmp_path / "career.json", seed=1)
    return TestClient(create_app(store=store, hub=SimHub(retry_s=0.2), career=career))


def test_fake_sim_state_and_emulator_commands(tmp_path):
    with make_client(tmp_path) as c:
        s = c.get("/api/settings").json()
        assert s["fake_sim"] is True and s["currency"] == "GBP"
        with c.websocket_connect("/api/live") as ws:
            state = ws.receive_json()
            assert state["sim"]["status"] == "fake"
        r = c.post("/api/fake", json={"action": "jump", "value": "cruise"})
        assert r.status_code == 200
        assert r.json()["phase"] == "cruise"
        r = c.post("/api/fake", json={"action": "set", "agl_ft": 1500, "speed_kt": 90, "heading": 370})
        assert r.json()["mode"] == "manual" and r.json()["target_heading"] == 10
        assert c.post("/api/fake", json={"action": "jump", "value": "nowhere"}).status_code == 422


def test_settings_switch_to_xplane_and_back(tmp_path):
    with make_client(tmp_path) as c:
        s = c.get("/api/settings").json()
        s.update(fake_sim=False, xplane_port=1)  # nothing listens on port 1
        assert c.put("/api/settings", json=s).status_code == 200
        assert c.get("/api/state").json()["sim"]["source"] == "xplane"
        assert c.post("/api/fake", json={"action": "pause"}).status_code == 409
        assert (tmp_path / "settings.json").exists()
        s.update(fake_sim=True)
        c.put("/api/settings", json=s)
        assert c.get("/api/state").json()["sim"]["status"] == "fake"


def test_accept_fly_and_cancel_a_job(tmp_path):
    with make_client(tmp_path) as c:
        career = c.get("/api/career").json()
        assert career["region"] == "Cornwall & Scilly"
        assert len(career["offers"]) == 8
        start_balance = career["company"]["balance_gbp"]
        job = career["offers"][0]
        assert c.post(f"/api/jobs/{job['id']}/accept").status_code == 200
        # Only one job at a time
        other = career["offers"][1]
        assert c.post(f"/api/jobs/{other['id']}/accept").status_code == 409
        career = c.get("/api/career").json()
        assert career["active"]["job"]["id"] == job["id"]
        assert job["id"] not in [o["id"] for o in career["offers"]]
        # The fake sim parks at the start and waits, then flies it on request
        state = c.get("/api/state").json()
        assert state["fake"]["mode"] == "job" and "waiting" in state["fake"]["phase"]
        assert state["job"]["job"]["id"] == job["id"]
        r = c.post("/api/fake", json={"action": "fly_job"})
        assert r.status_code == 200 and r.json()["mode"] == "job" and "waiting" not in r.json()["phase"]
        # Cancelling before take-off is free and puts the offer back
        assert c.post("/api/jobs/active/cancel").status_code == 200
        career = c.get("/api/career").json()
        assert career["active"] is None
        assert career["company"]["balance_gbp"] == start_balance
        assert career["offers"][0]["id"] == job["id"]
        assert c.post("/api/jobs/active/cancel").status_code == 409
        assert c.post("/api/fake", json={"action": "fly_job"}).status_code == 422


def test_swap_aircraft_and_reset(tmp_path):
    with make_client(tmp_path) as c:
        types = c.get("/api/aircraft-types").json()
        assert {t["id"] for t in types} >= {"r22", "c172", "c172_g1000"}
        r = c.put("/api/career/aircraft", json={"type_id": "c172"})
        assert r.status_code == 200
        assert r.json()["fleet"][0]["type_name"] == "Cessna 172 SP"
        assert all(o["required_category"] == ["piston_single"] for o in r.json()["offers"])
        assert c.put("/api/career/aircraft", json={"type_id": "a380"}).status_code == 409
        r = c.post("/api/career/reset")
        assert r.json()["company"]["balance_gbp"] == 18450
