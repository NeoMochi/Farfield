import asyncio
import os
import socket
import tempfile

import pytest
import uvicorn

# Never touch the real career save from tests (farfield.main builds an app on import).
os.environ.setdefault("FARFIELD_SAVE", os.path.join(tempfile.mkdtemp(prefix="farfield-test-"), "career.json"))

from farfield.fake_xplane import create_fake_xplane  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeXPlaneServer:
    """Runs the fake X-Plane web API in the test's event loop; can be stopped and restarted."""

    def __init__(self, port: int, **kw):
        self.port = port
        self.kw = kw
        self.app = None
        self._server: uvicorn.Server | None = None
        self._task: asyncio.Task | None = None

    async def start(self, **kw) -> None:
        self.app = create_fake_xplane(**{**self.kw, **kw})
        config = uvicorn.Config(self.app, host="127.0.0.1", port=self.port, log_level="warning", lifespan="on")
        self._server = uvicorn.Server(config)
        self._task = asyncio.create_task(self._server.serve())
        for _ in range(100):
            if self._server.started:
                return
            await asyncio.sleep(0.02)
        raise RuntimeError("fake X-Plane didn't start")

    async def stop(self) -> None:
        if self._server:
            self._server.should_exit = True
            self._server.force_exit = True
        if self._task:
            await self._task


@pytest.fixture
async def fake_xplane():
    server = FakeXPlaneServer(free_port(), seed=1)
    yield server
    await server.stop()
