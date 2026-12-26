"""Shared fixtures: the sample style, layout and story."""

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures() -> Path:
    return FIXTURES


@pytest.fixture
def style() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / "style.json").read_text(encoding="utf-8"))
    return data


@pytest.fixture
def beat() -> dict[str, Any]:
    return {"headline": "Works like a notepad", "fact": "470 $ left", "step": 1, "steps": 3}
