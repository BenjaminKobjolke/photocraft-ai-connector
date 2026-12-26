"""Settings of this machine, each with an environment override."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.getenv(name) or default


@dataclass(frozen=True)
class Settings:
    photocraft_cli: Path = field(
        default_factory=lambda: Path(_env("PHOTOCRAFT_CLI", r"C:\Program Files\PhotoCraft\photocraft-cli.exe"))
    )
    log_level: str = field(default_factory=lambda: _env("PHOTOCRAFT_CONNECTOR_LOG", "INFO").upper())
