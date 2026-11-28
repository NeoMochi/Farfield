"""Load and save settings.

Settings live in `app/backend/settings.local.json` (ignored by git).
Environment variables override the file at start-up:

- FARFIELD_FAKE_SIM=1   use the fake sim
- XPLANE_HOST=…         X-Plane host (default localhost)
- XPLANE_PORT=…         X-Plane web API port (default 8086)
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from pydantic import ValidationError

from .models import Settings

log = logging.getLogger("farfield.settings")

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "settings.local.json"


def _truthy(v: str) -> bool:
    return v.strip().lower() in ("1", "true", "yes", "on")


class SettingsStore:
    def __init__(self, path: Path | None = None, use_env: bool = True) -> None:
        self.path = Path(os.environ.get("FARFIELD_SETTINGS", path or DEFAULT_PATH))
        self.settings = self._load()
        if use_env:
            self._apply_env()

    def _load(self) -> Settings:
        if self.path.exists():
            try:
                return Settings.model_validate(json.loads(self.path.read_text()))
            except (OSError, ValueError, ValidationError) as e:
                log.warning("Couldn't read %s (%s); using defaults", self.path, e)
        return Settings()

    def _apply_env(self) -> None:
        env = os.environ
        changes: dict[str, object] = {}
        if "FARFIELD_FAKE_SIM" in env:
            changes["fake_sim"] = _truthy(env["FARFIELD_FAKE_SIM"])
        if env.get("XPLANE_HOST"):
            changes["xplane_host"] = env["XPLANE_HOST"]
        if env.get("XPLANE_PORT"):
            changes["xplane_port"] = int(env["XPLANE_PORT"])
        if changes:
            self.settings = self.settings.model_copy(update=changes)

    def save(self, new: Settings) -> Settings:
        self.settings = new
        try:
            self.path.write_text(json.dumps(new.model_dump(), indent=2) + "\n")
        except OSError as e:
            log.warning("Couldn't save settings to %s: %s", self.path, e)
        return new
