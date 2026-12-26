from pathlib import Path
from typing import Any

import pytest

from photocraft_connector import headlines
from photocraft_connector.client import Doc
from photocraft_connector.errors import ConnectorError


def named(doc: Doc) -> dict[str, dict[str, Any]]:
    return {params["name"]: params for _, params in doc.commands if "name" in params}


def test_layers_of_a_beat(style: dict[str, Any], beat: dict[str, Any]) -> None:
    made = named(headlines.layers(style, beat, lines=2))
    assert list(made) == ["Card", "Accent", "Headline", "Fact", "Steps"]
    assert made["Headline"]["text"] == "Works like a notepad"
    assert made["Steps"]["text"] == "1 / 3"


def test_fact_moves_down_by_one_line(style: dict[str, Any], beat: dict[str, Any]) -> None:
    one, two = (named(headlines.layers(style, beat, lines=lines)) for lines in (1, 2))
    head = style["panel"]["headline"]
    assert round(two["Fact"]["y"] - one["Fact"]["y"], 1) == round(head["fontSize"] * head["lineHeight"], 1)


def test_base_is_the_card_only(style: dict[str, Any]) -> None:
    assert list(named(headlines.layers(style))) == ["Card", "Accent"]


@pytest.mark.parametrize("side, last", [(0, "Image Border"), (410, "Image")])
def test_picture_layers(style: dict[str, Any], side: int, last: str) -> None:
    style["panel"]["image"]["side"] = side
    made = named(headlines.layers(style, {"image": "a.png"}, picture=Path("a.png"), size=(100, 100)))
    assert "Image Frame" in made and list(made)[-1] == last


def test_missing_picture(tmp_path: Path) -> None:
    with pytest.raises(ConnectorError, match="image not found"):
        headlines.picture_of({"image": "none.png"}, tmp_path)


def test_wrong_png_size(style: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Doc, "save", lambda self, png: [])
    monkeypatch.setattr(headlines, "png_size", lambda path: (10, 20))
    with pytest.raises(ConnectorError, match="10x20, expected 1920x1080"):
        headlines.render_base(style, tmp_path / "base.png")


def test_png_size_refuses_other_files(tmp_path: Path) -> None:
    other = tmp_path / "a.png"
    other.write_bytes(b"GIF89a")
    with pytest.raises(ConnectorError, match="is not a PNG"):
        headlines.png_size(other)


def test_render_all_result(style: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(headlines, "save", lambda doc, out, style: Path(out))
    beats = [{"headline": "One"}, {"headline": "Two"}]
    assert headlines.render_all(style, beats, tmp_path, only={2}) == {
        "base": str(tmp_path / "base.png"),
        "beats": [{"number": 2, "png": str(tmp_path / "beat_02.png")}],
    }
