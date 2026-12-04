"""Picks the data source (X-Plane or fake sim) and fans live state out to the UI."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import time
from collections.abc import Awaitable, Callable

from .career.career import Career
from .fakesim import FakeSim
from .models import FakeSimCommand, FakeSimInfo, FlightData, LiveState, Settings, SimStatus
from .xplane.client import XPlaneClient

log = logging.getLogger("farfield.hub")

Listener = Callable[[LiveState], Awaitable[None]]

FAKE_HZ = 10.0


class SimHub:
    def __init__(self, retry_s: float = 3.0, career: Career | None = None) -> None:
        self.career = career
        self._last_t: float | None = None
        self.state = LiveState()
        self.retry_s = retry_s
        self._task: asyncio.Task[None] | None = None
        self._listeners: set[asyncio.Queue[LiveState]] = set()
        self._source_key: tuple | None = None
        self.fake: FakeSim | None = None

    # ------------------------------------------------------------- sources

    def apply_settings(self, settings: Settings) -> None:
        """Start, or restart, the right source if connection settings changed."""
        key = (settings.fake_sim, settings.xplane_host, settings.xplane_port)
        if key == self._source_key and self._task and not self._task.done():
            return
        self._source_key = key
        self._stop_task()
        if settings.fake_sim:
            self._publish(SimStatus(status="fake", source="fake", detail="Fake sim: scripted R22 flight at Newquay."), None)
            self._task = asyncio.create_task(self._run_fake())
        else:
            self._publish(
                SimStatus(status="disconnected", source="xplane", detail=f"Connecting to X-Plane at {settings.xplane_host}:{settings.xplane_port}…"),
                None,
            )
            client = XPlaneClient(settings.xplane_host, settings.xplane_port, self._publish, retry_s=self.retry_s)
            self._task = asyncio.create_task(client.run())

    async def _run_fake(self) -> None:
        sim = self.fake = FakeSim(time_scale=float(os.environ.get("FARFIELD_FAKE_SPEED", "1") or 1))
        if self.career:
            sim.profile = self.career.aircraft_type
        dt = 1.0 / FAKE_HZ
        status = SimStatus(status="fake", source="fake", detail="Fake sim: scripted R22 flight at Newquay.")
        while True:
            sim.step(dt)
            self._publish(status, sim.flight(), 0.0 if sim.paused else dt * sim.time_scale)
            await asyncio.sleep(dt)

    def job_accepted(self) -> None:
        """With the fake sim on, park it at the new job's start, ready to go."""
        active = self.career.active if self.career else None
        if self.fake and active and self.career:
            self.fake.fly_route(active.job.legs, self.career.aircraft_type, hold=True)
            self._publish(self.state.sim, self.fake.flight(), 0.0)

    def sync_aircraft(self) -> None:
        """The company's aircraft changed: make the fake sim pretend to be it."""
        if self.fake and self.career:
            self.fake.profile = self.career.aircraft_type

    def fake_info(self) -> FakeSimInfo | None:
        sim = self.fake
        if sim is None:
            return None
        return FakeSimInfo(
            mode=sim.mode,  # type: ignore[arg-type]
            phase=sim.display_phase,
            paused=sim.paused,
            time_scale=sim.time_scale,
            engine_on=sim.engine_on,
            target_agl_ft=sim.target_agl_ft,
            target_speed_kt=sim.target_speed_kt,
            target_heading=sim.target_heading,
        )

    def fake_command(self, cmd: FakeSimCommand) -> FakeSimInfo:
        """Apply a flight emulator command. Raises LookupError if the fake sim is off."""
        sim = self.fake
        if sim is None:
            raise LookupError("The fake sim is off. Turn it on in Settings.")
        a = cmd.action
        if a == "pause":
            sim.paused = True
        elif a == "resume":
            sim.paused = False
        elif a == "restart":
            sim.restart()
        elif a == "speed":
            sim.time_scale = max(0.25, min(20.0, float(cmd.value or 1)))
        elif a == "jump":
            sim.jump(str(cmd.value))
        elif a == "mode":
            sim.set_mode(str(cmd.value))
        elif a == "engine":
            sim.set_mode("manual")
            sim.engine_on_manual = bool(cmd.value)
        elif a == "refuel":
            sim.refuel()
        elif a == "fly_job":
            active = self.career.active if self.career else None
            if active is None:
                raise ValueError("There's no active job to fly. Accept one on the Jobs tab first.")
            if sim.mode == "job" and sim.phase == "job_hold" and sim.route == active.job.legs:
                sim.go()
            else:
                sim.fly_route(active.job.legs, self.career.aircraft_type)  # type: ignore[union-attr]
        elif a == "set":
            sim.set_mode("manual")
            if cmd.agl_ft is not None:
                sim.target_agl_ft = cmd.agl_ft
            if cmd.speed_kt is not None:
                sim.target_speed_kt = cmd.speed_kt
            if cmd.heading is not None:
                sim.target_heading = cmd.heading % 360.0
        self._publish(self.state.sim, sim.flight(), 0.0)
        return self.fake_info()  # type: ignore[return-value]

    def _stop_task(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
        self._task = None
        self.fake = None

    async def stop(self) -> None:
        task = self._task
        self._stop_task()
        if task:
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task

    # ------------------------------------------------------------ fan-out

    def _publish(self, status: SimStatus, flight: FlightData | None, sim_dt: float | None = None) -> None:
        # Keep the last known flight while "connected" but between updates;
        # drop it when the source is gone so the UI never shows stale data.
        if flight is None and status.status in ("connected",) and self.state.sim.source == status.source:
            flight = self.state.flight
        career = self.career
        if career is not None and status.status in ("connected", "fake"):
            career.update(flight, self._sim_dt() if sim_dt is None else sim_dt)
        else:
            self._last_t = None
        self.state = LiveState(
            sim=status,
            flight=flight,
            fake=self.fake_info(),
            job=career.active if career else None,
            career_rev=career.rev if career else 0,
        )
        for q in list(self._listeners):
            if q.full():
                with contextlib.suppress(asyncio.QueueEmpty):
                    q.get_nowait()
            q.put_nowait(self.state)

    def _sim_dt(self) -> float:
        """Seconds since the last X-Plane update (pauses are handled by the tracker)."""
        now = time.monotonic()
        last, self._last_t = self._last_t, now
        if last is None:
            return 0.0
        dt = now - last
        return dt

    def notify(self) -> None:
        """Push the current state again (after a career change from the API)."""
        career = self.career
        self.state = self.state.model_copy(update={"job": career.active if career else None, "career_rev": career.rev if career else 0})
        for q in list(self._listeners):
            if q.full():
                with contextlib.suppress(asyncio.QueueEmpty):
                    q.get_nowait()
            q.put_nowait(self.state)

    def subscribe(self) -> asyncio.Queue[LiveState]:
        q: asyncio.Queue[LiveState] = asyncio.Queue(maxsize=1)
        q.put_nowait(self.state)
        self._listeners.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[LiveState]) -> None:
        self._listeners.discard(q)
