"""Reads the JSON files people write by hand."""

import json
from pathlib import Path
from typing import Any

from photocraft_connector.errors import ConnectorError


def load_json(path: str | Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ConnectorError(f"{path} not found") from error
    except ValueError as error:  # also text that is not UTF-8
        raise ConnectorError(f"{path} is not valid JSON: {error}") from error
