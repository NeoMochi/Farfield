"""Client for X-Plane 12's built-in local web API.

How it works (see developer.x-plane.com, "X-Plane web API"):

1. `GET /api/capabilities` tells us which API versions X-Plane offers
   (it only exists from 12.1.4; older 12.1.x builds only have v1).
2. `GET /api/<v>/datarefs?filter[name]=...` turns dataref names into numeric
   IDs. IDs stay the same for one X-Plane session but can change after a
   restart, so we look them up again on every reconnect.
3. A WebSocket at `ws://<host>:<port>/api/<v>` with a
   `dataref_subscribe_values` request makes X-Plane push
   `dataref_update_values` messages (about 10 a second, only changed values).
4. If the WebSocket can't be opened, we fall back to polling
   `GET /api/<v>/datarefs/<id>/value` a few times a second.

If X-Plane isn't running, is restarting, or has no flight loaded, we report
that and keep retrying. This never raises out of `run()`.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import websockets
from websockets.asyncio.client import connect as ws_connect

from ..models import FlightData, SimStatus
from .datarefs import DATAREFS
from .parse import (
    DatarefInfo,
    XPlaneAPIError,
    apply_update,
    build_flight,
    decode_value,
    parse_dataref_list,
    parse_error,
    pick_api_version,
    xplane_version,
)

log = logging.getLogger("farfield.xplane")

StateCallback = Callable[[SimStatus, FlightData | None], None]


class NoFlightLoaded(Exception):
    """X-Plane is up but has no datarefs yet (still on the main menu)."""


class XPlaneClient:
    def __init__(
        self,
        host: str,
        port: int,
        on_state: StateCallback,
        retry_s: float = 3.0,
        poll_hz: float = 4.0,
        timeout_s: float = 3.0,
    ) -> None:
        self.host = host
        self.port = port
        self.on_state = on_state
        self.retry_s = retry_s
        self.poll_hz = poll_hz
        self.timeout_s = timeout_s
        self._req_ids = itertools.count(1)
        self._version: str | None = None

    # ------------------------------------------------------------------ helpers

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def _emit(self, status: str, detail: str, flight: FlightData | None = None) -> None:
        self.on_state(
            SimStatus(status=status, source="xplane", detail=detail, xplane_version=self._version),  # type: ignore[arg-type]
            flight,
        )

    @staticmethod
    async def _json(resp: httpx.Response) -> Any:
        if not resp.content:
            return None
        try:
            return resp.json()
        except ValueError:
            return resp.text

    async def _get(self, http: httpx.AsyncClient, path: str, **kw: Any) -> Any:
        resp = await http.get(path, **kw)
        payload = await self._json(resp)
        if resp.status_code != 200:
            raise parse_error(resp.status_code, payload)
        return payload

    # --------------------------------------------------------------- main loop

    async def run(self) -> None:
        """Connect, stream values, and reconnect forever. Cancel to stop."""
        while True:
            try:
                await self._session()
                self._emit("disconnected", f"X-Plane closed the connection. Retrying every {self.retry_s:g} s.")
            except asyncio.CancelledError:
                raise
            except NoFlightLoaded:
                self._emit("waiting", "X-Plane is running. Waiting for a flight to load.")
            except XPlaneAPIError as e:
                if e.status == 403:
                    self._emit(
                        "disconnected",
                        "X-Plane is refusing connections. In X-Plane, open Settings › Network "
                        "and untick “Disable incoming traffic”.",
                    )
                else:
                    self._emit("disconnected", f"X-Plane web API error: {e}. Retrying.")
            except (httpx.HTTPError, OSError, websockets.exceptions.WebSocketException, asyncio.TimeoutError):
                self._version = None
                self._emit(
                    "disconnected",
                    f"Can't reach X-Plane at {self.host}:{self.port}. Retrying every {self.retry_s:g} s.",
                )
            except Exception as e:  # never crash the app
                log.exception("Unexpected error in X-Plane client")
                self._emit("disconnected", f"Unexpected error: {e}. Retrying.")
            await asyncio.sleep(self.retry_s)

    async def _session(self) -> None:
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout_s,
            headers={"Accept": "application/json"},
        ) as http:
            caps = await self._capabilities(http)
            self._version = xplane_version(caps)
            api = pick_api_version(caps)
            infos = await self._resolve(http, api)
            if not infos:
                raise NoFlightLoaded()
            missing = [d.name for d in DATAREFS if d.name not in infos]
            if missing:
                log.warning("These datarefs aren't available in this X-Plane: %s", ", ".join(missing))

            self._emit("connected", "Connected. Waiting for first values.")
            try:
                ws = await ws_connect(
                    f"ws://{self.host}:{self.port}/api/{api}",
                    open_timeout=self.timeout_s,
                    ping_interval=5,
                    ping_timeout=10,
                    max_size=None,
                )
            except websockets.exceptions.InvalidHandshake as e:
                log.warning("WebSocket refused (%s); falling back to REST polling", e)
                await self._poll(http, api, infos)
                return
            async with ws:
                await self._stream(ws, infos)

    async def _capabilities(self, http: httpx.AsyncClient) -> dict[str, Any] | None:
        try:
            caps = await self._get(http, "/api/capabilities")
        except XPlaneAPIError as e:
            if e.status == 404:
                return None  # X-Plane 12.1.1–12.1.3: v1 only, no capabilities endpoint
            raise
        return caps if isinstance(caps, dict) else None

    async def _resolve(self, http: httpx.AsyncClient, api: str) -> dict[str, DatarefInfo]:
        """Look up dataref IDs by name. Returns only the ones that exist."""
        params = [("filter[name]", d.name) for d in DATAREFS]
        try:
            payload = await self._get(http, f"/api/{api}/datarefs", params=params)
            return parse_dataref_list(payload)
        except XPlaneAPIError as e:
            if e.code != "invalid_dataref_name" and e.status != 404:
                raise
        # One or more names don't exist (or no flight is loaded yet).
        # Look them up one by one so a single missing dataref doesn't stop us.
        found: dict[str, DatarefInfo] = {}

        async def one(name: str) -> None:
            try:
                payload = await self._get(http, f"/api/{api}/datarefs", params=[("filter[name]", name)])
                found.update(parse_dataref_list(payload))
            except XPlaneAPIError as e:
                if e.status != 404:
                    raise

        await asyncio.gather(*(one(d.name) for d in DATAREFS))
        return found

    async def _stream(self, ws: Any, infos: dict[str, DatarefInfo]) -> None:
        id_to_info = {i.id: i for i in infos.values()}
        req_id = next(self._req_ids)
        await ws.send(
            json.dumps(
                {
                    "req_id": req_id,
                    "type": "dataref_subscribe_values",
                    "params": {"datarefs": [{"id": i.id} for i in infos.values()]},
                }
            )
        )
        values: dict[str, Any] = {}
        async for raw in ws:
            try:
                msg = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if msg.get("type") == "result":
                if msg.get("req_id") == req_id and not msg.get("success", False):
                    raise XPlaneAPIError(400, str(msg.get("error_code")), str(msg.get("error_message")))
                continue
            if apply_update(msg, id_to_info, values):
                self._emit("connected", "Live data from X-Plane.", build_flight(values))

    async def _poll(self, http: httpx.AsyncClient, api: str, infos: dict[str, DatarefInfo]) -> None:
        from .datarefs import BY_NAME

        values: dict[str, Any] = {}
        interval = 1.0 / self.poll_hz

        async def read(info: DatarefInfo) -> None:
            payload = await self._get(http, f"/api/{api}/datarefs/{info.id}/value")
            values[BY_NAME[info.name].key] = decode_value((payload or {}).get("data"), info.value_type)

        while True:
            await asyncio.gather(*(read(i) for i in infos.values()))
            self._emit("connected", "Live data from X-Plane (polling).", build_flight(values))
            await asyncio.sleep(interval)
