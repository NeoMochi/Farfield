"""Farfield backend: FastAPI app.

Routes
- GET  /api/state      latest live state (connection + flight data)
- WS   /api/live       pushes live state whenever it changes (≤10 a second)
- GET  /api/settings   current settings
- PUT  /api/settings   save settings (reconnects if host/port/fake sim changed)
- POST /api/fake       flight emulator commands for the fake sim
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

from .hub import SimHub
from .models import FakeSimCommand, FakeSimInfo, LiveState, Settings
from .settings import SettingsStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app(store: SettingsStore | None = None, hub: SimHub | None = None) -> FastAPI:
    store = store or SettingsStore()
    hub = hub or SimHub()

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        hub.apply_settings(store.settings)
        yield
        await hub.stop()

    app = FastAPI(title="Farfield", lifespan=lifespan)
    app.state.store = store
    app.state.hub = hub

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
