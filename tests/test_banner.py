from pathlib import Path

import pytest
from PIL import Image

from photocraft_connector import banner
from photocraft_connector.client import Doc
from photocraft_connector.errors import ConnectorError


def test_subject_of_a_transparent_picture(tmp_path: Path) -> None:
    picture = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    picture.paste((255, 0, 0, 255), (10, 20, 40, 80))
    picture.save(tmp_path / "art.png")
    assert banner.subject(tmp_path / "art.png", tmp_path / "cut.png") == (30, 60, 0)


def test_subject_on_a_plain_colour(tmp_path: Path) -> None:
    picture = Image.new("RGB", (400, 400), "white")
    picture.paste((0, 0, 0), (150, 150, 250, 250))
    picture.save(tmp_path / "art.png")
    assert banner.subject(tmp_path / "art.png", tmp_path / "cut.png") == (200, 200, 50)


def test_empty_picture_has_no_subject(tmp_path: Path) -> None:
    Image.new("RGB", (50, 50), "white").save(tmp_path / "art.png")
    assert banner.subject(tmp_path / "art.png", tmp_path / "cut.png") is None


def test_font_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ConnectorError, match="font family"):
        banner.panel({"font": "Roboto.ttf"}, "K", "T", tmp_path / "a.png", tmp_path / "none.png")


def test_title_in_the_unsafe_zone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(Doc, "measure", lambda self: [{"bounds": [80, 1300, 500, 1581]}])
    with pytest.raises(ConnectorError, match="bottom 340 px"):
        banner.panel({}, "K", "T", tmp_path / "a.png", tmp_path / "none.png")
