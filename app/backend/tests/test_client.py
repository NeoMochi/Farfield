"""X-Plane client against the fake X-Plane web API: parsing and reconnect logic."""

import asyncio

from farfield.models import FlightData, SimStatus
from farfield.xplane.client import XPlaneClient


class Recorder:
    def __init__(self):
        self.events: list[tuple[SimStatus, FlightData | None]] = []

    def __call__(self, status, flight):
        self.events.append((status, flight))

    @property
    def last(self):
        return self.events[-1][0].status if self.events else None

    async def wait_for(self, pred, timeout=5.0):
        loop = asyncio.get_running_loop()
        end = loop.time() + timeout
        while loop.time() < end:
            if self.events and pred(*self.events[-1]):
                return self.events[-1]
            await asyncio.sleep(0.02)
        raise AssertionError(f"timed out; last status: {self.last}, last detail: {self.events[-1][0].detail if self.events else None}")


async def test_streams_live_values(fake_xplane):
    await fake_xplane.start()
    rec = Recorder()
    task = asyncio.create_task(XPlaneClient("127.0.0.1", fake_xplane.port, rec, retry_s=0.2).run())
    try:
        status, flight = await rec.wait_for(lambda s, f: s.status == "connected" and f is not None)
        assert flight.aircraft_icao == "R22"
        assert flight.aircraft_name == "Robinson R22 Beta II"
        assert flight.on_ground is True
        assert 380 < flight.altitude_msl_ft < 390
        assert status.xplane_version == "12.1.4 (fake)"
    finally:
        task.cancel()


async def test_not_connected_then_recovers_when_sim_starts(fake_xplane):
    rec = Recorder()
    task = asyncio.create_task(XPlaneClient("127.0.0.1", fake_xplane.port, rec, retry_s=0.2).run())
    try:
        await rec.wait_for(lambda s, f: s.status == "disconnected")
        await fake_xplane.start()
        await rec.wait_for(lambda s, f: s.status == "connected" and f is not None)
        # X-Plane quits…
        await fake_xplane.stop()
        await rec.wait_for(lambda s, f: s.status == "disconnected")
        # …and starts again with new dataref IDs
        await fake_xplane.start(seed=2)
        _, flight = await rec.wait_for(lambda s, f: s.status == "connected" and f is not None)
        assert flight.aircraft_icao == "R22"
    finally:
        task.cancel()


async def test_waiting_when_no_flight_loaded(fake_xplane):
    await fake_xplane.start(flight_loaded=False)
    rec = Recorder()
    task = asyncio.create_task(XPlaneClient("127.0.0.1", fake_xplane.port, rec, retry_s=0.2).run())
    try:
        await rec.wait_for(lambda s, f: s.status == "waiting")
        fake_xplane.app.state.flight_loaded = True
        await rec.wait_for(lambda s, f: s.status == "connected" and f is not None)
    finally:
        task.cancel()


async def test_v1_only_xplane(fake_xplane):
    await fake_xplane.start(versions=("v1",))
    rec = Recorder()
    task = asyncio.create_task(XPlaneClient("127.0.0.1", fake_xplane.port, rec, retry_s=0.2).run())
    try:
        await rec.wait_for(lambda s, f: s.status == "connected" and f is not None)
    finally:
        task.cancel()
