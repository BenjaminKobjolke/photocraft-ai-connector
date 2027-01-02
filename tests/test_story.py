import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from photocraft_connector import story
from photocraft_connector.errors import ConnectorError


def frame(**changes: Any) -> dict[str, Any]:
    return {"id": "01", "slug": "a", "top": [["Hero", "Hi"]], **changes}


@pytest.fixture
def layout(fixtures: Path) -> story.Layout:
    return story.load_layout(fixtures / "layout.json")


def test_template_is_relative_to_the_layout(layout: story.Layout, fixtures: Path) -> None:
    assert Path(layout.template) == fixtures / "scene.psd"


def test_commands_of_a_frame(layout: story.Layout, fixtures: Path) -> None:
    page = story.load_frames(fixtures / "story.json")[0]
    commands = story.document(page, layout, Path("folder")).commands
    bold, regular, hero = {"wght": 700, "wdth": 100}, {"wght": 400, "wdth": 100}, {"wght": 900, "wdth": 115}
    assert commands == [
        ("layer.select", {"name": "Background"}),
        (
            "file.placeEmbedded",
            {"path": "folder/art/01-frage.png", "center": [540, 1190], "scale": 103, "smartObject": False},
        ),
        ("layer.setProps", {"name": "Art"}),
        ("layer.select", {"name": "Body"}),
        ("type.edit", {"text": "Für dich:\n„Was wäre, wenn?“", "box": [170, 250, 840, 183]}),
        ("type.setStyle", {"variations": regular}),
        ("type.setStyle", {"range": [11, 19], "variations": bold, "color": "#a8ff00"}),
        ("layer.select", {"name": "Hero"}),
        ("type.edit", {"text": "Jetzt anfangen", "box": [90, 412, 920, 164]}),
        ("type.setStyle", {"variations": hero, "color": "#edefee"}),
        ("layer.select", {"name": "Bottom Body"}),
        ("type.edit", {"text": "Bis bald", "box": [90, 1519, 920, 122]}),
        ("type.setStyle", {"variations": regular}),
        ("layer.select", {"name": "Accent"}),
        ("layer.setProps", {"visible": False}),
        ("layer.select", {"name": "Bottom Accent"}),
        ("layer.setProps", {"visible": False}),
        ("layer.select", {"name": "Shade Top"}),
        ("gradient.fill.set", {"transparency": [[0, 0], [0.7115, 0], [0.7427, 88], [1, 88]]}),
        ("layer.select", {"name": "Shade Bottom"}),
        ("gradient.fill.set", {"transparency": [[0, 88], [0.2089, 88], [0.2401, 0], [1, 0]]}),
        ("layer.select", {"name": "Logo"}),
        ("layer.setProps", {"visible": True}),
        ("layer.translate", {"dx": 30, "dy": -200}),
        ("layer.select", {"name": "Web Icon"}),
        ("layer.setProps", {"visible": True}),
        ("layer.translate", {"dx": 30, "dy": -200}),
        ("layer.select", {"name": "Web"}),
        ("layer.setProps", {"visible": True}),
        ("layer.translate", {"dx": 30, "dy": -200}),
    ]


def test_defaults_come_from_the_layout(layout: story.Layout, fixtures: Path) -> None:
    commands = story.document(story.load_frames(fixtures / "story.json")[1], layout, Path("folder")).commands
    assert commands[1][1]["center"] == [540, 960] and commands[1][1]["scale"] == 100
    assert commands[-3:] == [
        ("gradient.fill.set", {"transparency": [[0, 0], [0.7125, 0], [0.8271, 78], [1, 78]]}),
        ("layer.select", {"name": "Shade Bottom"}),
        ("layer.setProps", {"visible": False}),
    ]


def test_background_colour_replaces_the_picture(layout: story.Layout, tmp_path: Path) -> None:
    entry = frame(bottom=[["Body", "Bye"]], background="#203040", logo=[0, 0])
    (tmp_path / "story.json").write_text(json.dumps([entry]), encoding="utf-8")
    commands = story.document(story.load_frames(tmp_path / "story.json")[0], layout, tmp_path).commands
    assert commands[:3] == [
        ("layer.select", {"name": "Background"}),
        ("layer.newFillLayer.solidColor", {"color": "#203040"}),
        ("layer.setProps", {"name": "Background Color"}),
    ]
    shades = commands.index(("layer.select", {"name": "Shade Top"}))
    assert commands[shades : shades + 5] == [
        ("layer.select", {"name": "Shade Top"}),
        ("layer.setProps", {"visible": False}),
        ("layer.select", {"name": "Shade Bottom"}),
        ("layer.setProps", {"visible": False}),
        ("layer.select", {"name": "Logo"}),
    ]
    assert not {"file.placeEmbedded", "gradient.fill.set"} & {command for command, _ in commands}


@pytest.mark.parametrize(
    "entry, message",
    [
        (frame(bottom=[["Hero", "Again"]]), "layer Hero is used twice"),
        (frame(top=[["Heading", "Hi"]]), "layer Heading is not in the layout"),
        (frame(top=[["Hero", "Hi", {"mark": "Ho"}]]), "mark 'Ho' is not in the text"),
        (frame(top=[["Hero", "Hi", {"colour": "#fff"}]]), "colour"),
        (frame(fad=3), "fad"),
        (frame(background="nocolour"), "01-a: background 'nocolour'"),
        (frame(background="#20304"), "01-a: background '#20304'"),
        (frame(background="#203040\n"), "01-a: background '#203040"),
        (frame(background=""), "01-a: background ''"),
        (frame(background=203040), "01-a: background 203040"),
        (frame(background="#203040", art=[540, 960, 100]), "01-a: art has no effect"),
        (frame(background="#203040", fade=0), "01-a: fade has no effect"),
        (frame(background="#203040", shade=0), "01-a: shade has no effect"),
        ({"id": "01", "top": []}, "slug"),
        ("01", "01"),
    ],
)
def test_bad_frames(entry: Any, message: str, layout: story.Layout, tmp_path: Path) -> None:
    (tmp_path / "story.json").write_text(json.dumps([entry]), encoding="utf-8")
    with pytest.raises(ConnectorError, match=message):
        for page in story.load_frames(tmp_path / "story.json"):
            story.document(page, layout, tmp_path)


def test_bad_layout(tmp_path: Path) -> None:
    (tmp_path / "layout.json").write_text('{"template": "scene.psd", "layers": {}}', encoding="utf-8")
    with pytest.raises(ConnectorError, match="mark_color"):
        story.load_layout(tmp_path / "layout.json")


def test_unknown_id(fixtures: Path, tmp_path: Path) -> None:
    shutil.copy(fixtures / "story.json", tmp_path)
    with pytest.raises(ConnectorError, match="no frame 09"):
        story.build_story(tmp_path, fixtures / "layout.json", ["01", "09"])


@pytest.fixture
def jpgs(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """The JPEGs that ffmpeg is told to write; nothing is rendered."""
    paths: list[Path] = []
    monkeypatch.setattr(story.TemplateDoc, "save", lambda self, png: None)
    monkeypatch.setattr(story, "execute", lambda args, name: paths.append(Path(args[-1])))
    return paths


def story_folder(folder: Path, fixtures: Path, **keys: Any) -> Path:
    """A story of one frame; returns its layout.json, which has `keys` besides those of the fixture."""
    (folder / "story.json").write_text(json.dumps([frame()]), encoding="utf-8")
    data = json.loads((fixtures / "layout.json").read_text(encoding="utf-8"))
    (folder / "layout.json").write_text(json.dumps({**data, **keys}), encoding="utf-8")
    return folder / "layout.json"


@pytest.mark.parametrize(
    "keys, argument, expected",
    [
        ({}, None, "whatsapp"),
        ({"posts_folder": "instagram"}, None, "instagram"),
        ({}, "instagram", "instagram"),
        ({"posts_folder": "instagram"}, "whatsapp", "whatsapp"),
        ({"posts_folder": "../x"}, "whatsapp", "whatsapp"),
    ],
)
def test_posts_folder(
    keys: dict[str, Any], argument: str | None, expected: str, fixtures: Path, tmp_path: Path, jpgs: list[Path]
) -> None:
    story.build_story(tmp_path, story_folder(tmp_path, fixtures, **keys), posts_folder=argument)
    assert jpgs == [tmp_path / expected / "01-a.jpg"]
    assert jpgs[0].parent.is_dir()


BAD_FOLDERS = ["", ".", "..", "a/b", "a\\b", "/a", "C:", "C:a", "a:b", "a.", "a ", "a\n", "NUL.jpg"]


@pytest.mark.parametrize(
    "keys, argument",
    [({"posts_folder": value}, None) for value in [*BAD_FOLDERS, None, 5, ["a"]]] + [({}, bad) for bad in BAD_FOLDERS],
)
def test_bad_posts_folder(
    keys: dict[str, Any], argument: str | None, fixtures: Path, tmp_path: Path, jpgs: list[Path]
) -> None:
    value = keys.get("posts_folder", argument)
    with pytest.raises(ConnectorError, match=re.escape(f"posts_folder {value!r}")):
        story.build_story(tmp_path, story_folder(tmp_path, fixtures, **keys), posts_folder=argument)
    assert jpgs == []
