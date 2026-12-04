from fastapi.testclient import TestClient

from farfield.hub import SimHub
from farfield.main import create_app
from farfield.settings import SettingsStore


def make_client(tmp_path):
    store = SettingsStore(path=tmp_path / "settings.json", use_env=False)
    return TestClient(create_app(store=store, hub=SimHub(retry_s=0.2)))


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
