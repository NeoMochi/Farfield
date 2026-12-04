"""Farfield backend: FastAPI app.

Routes
- GET  /api/state      latest live state (connection + flight data)
- WS   /api/live       pushes live state whenever it changes (≤10 a second)
- GET  /api/settings   current settings
- PUT  /api/settings   save settings (reconnects if host/port/fake sim changed)
- POST /api/fake       flight emulator commands for the fake sim
- GET  /api/career                  company, fleet, job offers, active job, results
- POST /api/jobs/refresh            new job offers
- POST /api/jobs/{id}/accept        accept an offer; it becomes the active job
- POST /api/jobs/active/cancel      cancel the active job
- POST /api/jobs/result/dismiss     close the result screen
- PUT  /api/career/aircraft         swap the company's aircraft type (milestone 2 stand-in for the fleet)
- POST /api/career/reset            start a new career
- /                    the built UI (app/frontend/dist), if it has been built
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel

from .career.aircraft import TYPES
from .career.career import Career, CareerError
from .hub import SimHub
from .models import ActiveJob, CareerState, FakeSimCommand, FakeSimInfo, JobResult, LiveState, Settings
from .settings import SettingsStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class AircraftChoice(BaseModel):
    type_id: str


class AircraftTypeInfo(BaseModel):
    id: str
    name: str
    category: str
    xplane_folder: str


def create_app(store: SettingsStore | None = None, hub: SimHub | None = None, career: Career | None = None) -> FastAPI:
    store = store or SettingsStore()
    career = career or (hub.career if hub and hub.career else None) or Career()
    hub = hub or SimHub()
    hub.career = career

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        hub.apply_settings(store.settings)
        yield
        await hub.stop()

    app = FastAPI(title="Farfield", lifespan=lifespan)
    app.state.store = store
    app.state.hub = hub
    app.state.career = career

    def career_call(fn, *args):
        try:
            out = fn(*args)
        except CareerError as e:
            raise HTTPException(status_code=409, detail=str(e)) from e
        hub.notify()
        return out

    @app.get("/api/state")
    async def get_state() -> LiveState:
        return hub.state

    @app.websocket("/api/live")
    async def live(ws: WebSocket) -> None:
        await ws.accept()
        q = hub.subscribe()
        try:
            while True:
                state = await q.get()
                await ws.send_text(state.model_dump_json())
        except (WebSocketDisconnect, RuntimeError, asyncio.CancelledError):
            pass
        finally:
            hub.unsubscribe(q)

    @app.get("/api/settings")
    async def get_settings() -> Settings:
        return store.settings

    @app.put("/api/settings")
    async def put_settings(new: Settings) -> Settings:
        saved = store.save(new)
        hub.apply_settings(saved)
        return saved

    @app.post("/api/fake")
    async def fake_command(cmd: FakeSimCommand) -> FakeSimInfo:
        try:
            return hub.fake_command(cmd)
        except LookupError as e:
            raise HTTPException(status_code=409, detail=str(e)) from e
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e)) from e

    @app.get("/api/career")
    async def get_career() -> CareerState:
        return career.view()

    @app.get("/api/aircraft-types")
    async def aircraft_types() -> list[AircraftTypeInfo]:
        return [AircraftTypeInfo(id=t.id, name=t.name, category=t.category, xplane_folder=t.xplane_folder) for t in TYPES.values()]

    @app.post("/api/jobs/refresh")
    async def refresh_jobs() -> CareerState:
        career_call(career.refresh_offers)
        return career.view()

    @app.post("/api/jobs/{job_id}/accept")
    async def accept_job(job_id: str) -> ActiveJob:
        out = career_call(career.accept, job_id)
        hub.job_accepted()
        return out

    @app.post("/api/jobs/active/cancel")
    async def cancel_job() -> JobResult | None:
        return career_call(career.cancel, hub.state.flight)

    @app.post("/api/jobs/result/dismiss")
    async def dismiss_result() -> CareerState:
        career_call(career.dismiss_result)
        return career.view()

    @app.put("/api/career/aircraft")
    async def set_aircraft(choice: AircraftChoice) -> CareerState:
        career_call(career.set_aircraft_type, choice.type_id)
        hub.sync_aircraft()
        return career.view()

    @app.post("/api/career/reset")
    async def reset_career() -> CareerState:
        career_call(career.reset)
        hub.sync_aircraft()
        return career.view()

    if (FRONTEND_DIST / "index.html").exists():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        async def spa(path: str) -> FileResponse:
            f = FRONTEND_DIST / path
            if path and f.is_file() and FRONTEND_DIST in f.resolve().parents:
                return FileResponse(f)
            return FileResponse(FRONTEND_DIST / "index.html")
    else:

        @app.get("/", include_in_schema=False)
        async def no_ui() -> HTMLResponse:
            return HTMLResponse(
                "<h1>Farfield backend is running</h1><p>The UI hasn't been built yet. "
                "Run <code>./run.sh</code> from the project folder.</p>"
            )

    return app


app = create_app()
