"""Renders with the installed PhotoCraft; skipped where it is missing."""

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from photocraft_connector import banner, headlines, story
from photocraft_connector.client import CLI, Doc, kinds

pytestmark = pytest.mark.skipif(not CLI.is_file(), reason="PhotoCraft not installed")


def test_measure_and_save(tmp_path: Path) -> None:
    doc = Doc(64, 64)
    doc.cmd("type.create", x=4, y=40, text="Ä „a“", name="Title", size=20)
    left, top, right, bottom = doc.measure()[0]["bounds"]
    assert 0 <= left < right <= 64 and top < bottom <= 64
    doc.save(tmp_path / "t.png")
    assert headlines.png_size(tmp_path / "t.png") == (64, 64)
    assert kinds(tmp_path / "t.psd")["Title"] == "Type"


def test_headline_lines(style: dict[str, Any]) -> None:
    assert headlines.measure(style, {"headline": "One"})[0] == 1
    assert headlines.measure(style, {"headline": "One two three four five six seven"})[0] > 1


def test_headline_panel(style: dict[str, Any], beat: dict[str, Any], tmp_path: Path) -> None:
    base = headlines.render_base(style, tmp_path / "base.png")
    png = headlines.render_beat(style, {**beat, "image": str(base)}, tmp_path / "beat_01.png")
    assert headlines.png_size(png) == (1920, 1080)
    found = kinds(png.with_suffix(".psd"))
    assert found["Headline"] == found["Fact"] == found["Steps"] == "Type" and "Image" in found


def test_banner(tmp_path: Path) -> None:
    png = tmp_path / "t-panel.png"
    title = "Ein Titel, der für die Breite des Bildes viel zu lang ist\nzweite Zeile"
    banner.panel({}, "Kicker", title, png, tmp_path / "none.png")
    assert headlines.png_size(png) == (banner.WIDTH, banner.HEIGHT)
    found = kinds(png.with_suffix(".psd"))
    assert found["Title"] == found["Kicker"] == "Type" and "Banner" in found


def template(path: Path) -> None:
    """A template with the layers a story needs, in a font PhotoCraft ships."""
    doc = Doc(1080, 1920, "#101211")
    for name in ("Shade Bottom", "Shade Top"):
        doc.cmd("layer.newFillLayer.gradient", angle=90, stops=[[0, "#101211"], [1, "#101211"]])
        doc.cmd("layer.setProps", name=name)
    # The text differs from the name: PhotoCraft renames a layer that is named after its text on type.edit.
    for name in ("Hero", "Body", "Accent", "Bottom Accent", "Bottom Body", "Logo", "Web Icon", "Web"):
        doc.cmd("type.create", x=80, y=400, box=[80, 400, 920, 200], text="Text", name=name, font="Inter", size=48)
    doc.save(path.with_suffix(".png"))


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_story(fixtures: Path, tmp_path: Path) -> None:
    template(tmp_path / "scene.psd")
    for name in ("layout.json", "story.json"):
        shutil.copy(fixtures / name, tmp_path)
    for stem in ("01-frage", "02-kurz"):
        Doc(1080, 1920, "#806040").save(tmp_path / "art" / f"{stem}.png")
    story.build_story(tmp_path, tmp_path / "layout.json", ["01"])
    assert headlines.png_size(tmp_path / "01-frage.png") == (1080, 1920)
    found = kinds(tmp_path / "01-frage.psd")
    assert found["Body"] == found["Hero"] == found["Bottom Body"] == "Type" and "Art" in found
    assert (tmp_path / "whatsapp" / "01-frage.jpg").read_bytes()[:2] == b"\xff\xd8"
    assert not (tmp_path / "02-kurz.psd").exists()


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_story_frame_without_a_picture(fixtures: Path, tmp_path: Path) -> None:
    template(tmp_path / "scene.psd")
    shutil.copy(fixtures / "layout.json", tmp_path)
    entry = {"id": "01", "slug": "a", "top": [["Hero", "Hi"]], "background": "#203040"}
    (tmp_path / "story.json").write_text(json.dumps([entry]), encoding="utf-8")
    story.build_story(tmp_path, tmp_path / "layout.json", posts_folder="instagram")
    found = kinds(tmp_path / "01-a.psd")
    assert found["Background Color"] == "Fill" and found["Hero"] == "Type" and "Art" not in found
    assert (tmp_path / "instagram" / "01-a.jpg").read_bytes()[:2] == b"\xff\xd8"
    assert not (tmp_path / "whatsapp").exists()
