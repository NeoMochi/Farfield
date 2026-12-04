"""A stand-in for X-Plane's web API, driven by the fake sim.

Used by the tests, and handy for checking the real X-Plane code path without
the sim:

    uv run python -m farfield.fake_xplane --port 8086

then start Farfield with the fake sim OFF; it will "connect to X-Plane".

It implements only what Farfield uses, following the official docs:
GET /api/capabilities, GET /api/<v>/datarefs?filter[name]=…,
GET /api/<v>/datarefs/<id>/value, and the WebSocket at /api/<v> with
dataref_subscribe_values → result + dataref_update_values at 10 Hz.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import contextlib
import json
import random
from typing import Any

from fastapi import FastAPI, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

from .fakesim import FakeSim
from .xplane.datarefs import DATAREFS

UPDATE_HZ = 10.0


def _encode(value: Any, value_type: str) -> Any:
    if value_type == "data":
        return base64.b64encode(str(value).encode() + b"\x00" * 4).decode()
    return value


def create_fake_xplane(
    seed: int | None = None,
    flight_loaded: bool = True,
    speed: float = 1.0,
    versions: tuple[str, ...] = ("v1", "v2"),
) -> FastAPI:
    rng = random.Random(seed)
    # Real X-Plane gives datarefs different IDs each session; so do we.
    ids = rng.sample(range(1000, 99999), len(DATAREFS))
    by_id = {i: d for i, d in zip(ids, DATAREFS)}
    by_name = {d.name: i for i, d in by_id.items()}

    sim = FakeSim()

    async def ticker() -> None:
        dt = 1.0 / UPDATE_HZ
        while True:
            await asyncio.sleep(dt)
            sim.step(dt * speed)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        task = asyncio.create_task(ticker())
        yield
        task.cancel()

    app = FastAPI(title="Fake X-Plane web API", lifespan=lifespan)
    app.state.sim = sim
    app.state.flight_loaded = flight_loaded

    def raw(dref_id: int) -> Any:
        d = by_id[dref_id]
        return _encode(app.state.sim.values()[d.key], d.value_type)

    def err(status: int, code: str, message: str) -> JSONResponse:
        return JSONResponse({"error_code": code, "error_message": message}, status_code=status)

    @app.get("/api/capabilities")
    async def capabilities() -> dict[str, Any]:
        return {"api": {"versions": list(versions)}, "x-plane": {"version": "12.1.4 (fake)"}}

    @app.get("/api/{v}/datarefs")
    async def datarefs(v: str, request: Request) -> Any:
        names = request.query_params.getlist("filter[name]")
        if not app.state.flight_loaded:
            return err(404, "invalid_dataref_name", f"Dataref {names[0] if names else ''} doesn't exist")
        for n in names:
            if n not in by_name:
                return err(404, "invalid_dataref_name", f"Dataref {n} doesn't exist")
        chosen = names or [d.name for d in DATAREFS]
        data = [
            {"id": by_name[n], "name": n, "value_type": by_id[by_name[n]].value_type}
            for n in sorted(set(chosen))
        ]
        return {"data": data}

    @app.get("/api/{v}/datarefs/{dref_id}/value")
    async def value(v: str, dref_id: int, index: int | None = Query(default=None)) -> Any:
        if dref_id not in by_id or not app.state.flight_loaded:
            return err(404, "invalid_dataref_id", f"Dataref {dref_id} doesn't exist")
        return {"data": raw(dref_id)}

    @app.websocket("/api/{v}")
    async def ws(v: str, socket: WebSocket) -> None:
        await socket.accept()
        subscribed: set[int] = set()
        last: dict[int, Any] = {}

        async def push() -> None:
            while True:
                changed = {}
                for i in subscribed:
                    val = raw(i)
                    if last.get(i, object()) != val:
                        changed[str(i)] = val
                        last[i] = val
                if changed:
                    await socket.send_text(json.dumps({"type": "dataref_update_values", "data": changed}))
                await asyncio.sleep(1.0 / UPDATE_HZ)

        pusher = asyncio.create_task(push())
        try:
            while True:
                msg = json.loads(await socket.receive_text())
                if msg.get("type") == "dataref_subscribe_values":
                    wanted = [int(d["id"]) for d in msg.get("params", {}).get("datarefs", [])]
                    bad = [i for i in wanted if i not in by_id]
                    if bad:
                        await socket.send_text(
                            json.dumps(
                                {
                                    "req_id": msg.get("req_id"),
                                    "type": "result",
                                    "success": False,
                                    "error_code": "invalid_dataref_id",
                                    "error_message": f"Dataref {bad[0]} doesn't exist",
                                }
                            )
                        )
                        continue
                    subscribed.update(wanted)
                    await socket.send_text(json.dumps({"req_id": msg.get("req_id"), "type": "result", "success": True}))
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            pusher.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await pusher

    return app


def main() -> None:  # pragma: no cover - manual tool
    import uvicorn

    p = argparse.ArgumentParser(description="Fake X-Plane web API for testing Farfield")
    p.add_argument("--port", type=int, default=8086)
    p.add_argument("--speed", type=float, default=1.0, help="speed up the scripted flight")
    args = p.parse_args()
    print(f"Fake X-Plane web API on http://localhost:{args.port}  (Ctrl+C to stop)")
    uvicorn.run(create_fake_xplane(speed=args.speed), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":  # pragma: no cover
    main()
