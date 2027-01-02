"""Builds story frames from a brand's template PSD (layout.json) and the wording of one story (story.json).

The template holds the layers named below and one text layer for every entry of the layout's `layers`.
The keys of both files are the fields of the dataclasses; README.md describes them.
"""

import re
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

from photocraft_connector.app_logger import AppLogger
from photocraft_connector.client import TemplateDoc, execute
from photocraft_connector.errors import ConnectorError
from photocraft_connector.json_file import load_json

BACKGROUND, ART, SHADE_TOP, SHADE_BOTTOM = "Background", "Art", "Shade Top", "Shade Bottom"
BACKGROUND_COLOR = "Background Color"
LOGO_LAYERS = ("Logo", "Web Icon", "Web")

Axes = dict[str, float]


@dataclass(frozen=True)
class Layer:
    """Style of a text layer. A saved PSD loses the font axes, so they are set again after every text edit."""

    leading: int
    axes: Axes
    mark_axes: Axes  # of a marked phrase


@dataclass(frozen=True)
class Layout:
    """The brand's values, in px of the template. `top` to `right` is the text zone that the apps leave free."""

    template: str
    mark_color: str
    top: int
    bottom: int
    left: int
    right: int
    height: int
    gap: int  # between text layers
    fade: int  # length of the shade's fade
    shade: int  # opacity of the text shade in percent
    art: Sequence[float]  # centre x, centre y, scale in percent
    layers: dict[str, Layer]
    posts_folder: str = "whatsapp"  # folder in the story folder for the JPEGs to post

    def __post_init__(self) -> None:
        name = self.posts_folder
        # Windows drops dots and spaces at the end of a name, so ".. " would be the parent folder.
        plain = isinstance(name, str) and re.fullmatch(r'[^<>:"/\\|?*\x00-\x1f]*[^<>:"/\\|?*\x00-\x1f. ]', name)
        if not plain or PureWindowsPath(name).is_reserved():
            raise ConnectorError(f"posts_folder {name!r} is not one plain folder name")


@dataclass(frozen=True)
class Text:
    layer: str
    text: str
    indent: int = 0
    color: str | None = None
    mark: str | None = None  # phrase set bold and in the mark colour


@dataclass(frozen=True)
class Frame:
    """One frame; what is None comes from the layout."""

    id: str
    slug: str
    top: list[Text] = field(default_factory=list)
    bottom: list[Text] = field(default_factory=list)
    art: Sequence[float] | None = None
    gap: int | None = None
    fade: int | None = None
    shade: int | None = None
    logo: Sequence[int] | None = None  # show logo and web address, moved by (dx, dy)
    background: str | None = None  # #rrggbb, instead of a picture and its shades

    @property
    def stem(self) -> str:
        return f"{self.id}-{self.slug}"


def load_layout(path: Path, *, posts_folder: str | None = None) -> Layout:
    """Read layout.json; `posts_folder` replaces the one of the file."""
    data = load_json(path)
    try:
        if posts_folder is not None:
            data = {**data, "posts_folder": posts_folder}
        layers = {name: Layer(**layer) for name, layer in data["layers"].items()}
        return Layout(**{**data, "layers": layers, "template": str(path.parent / data["template"])})
    except (AttributeError, KeyError, TypeError) as error:
        raise ConnectorError(f"{path}: {error}") from error


def load_frames(path: Path) -> list[Frame]:
    entries = load_json(path)
    if not isinstance(entries, list):
        raise ConnectorError(f"{path}: expected a list of frames")
    return [_frame(entry, path) for entry in entries]


def _frame(entry: Any, path: Path) -> Frame:
    try:
        texts = {
            group: [Text(layer, text, **(options[0] if options else {})) for layer, text, *options in entry[group]]
            for group in ("top", "bottom")
            if group in entry
        }
        return Frame(**{**entry, **texts})
    except (TypeError, ValueError) as error:
        raise ConnectorError(f"{path}: {error} in {entry}") from error


def document(frame: Frame, layout: Layout, folder: Path) -> TemplateDoc:
    """The commands that turn the template into one frame."""
    _check(frame, layout)
    doc = TemplateDoc(layout.template)
    doc.cmd("layer.select", name=BACKGROUND)
    if frame.background is None:
        x, y, scale = layout.art if frame.art is None else frame.art
        doc.place(folder / "art" / f"{frame.stem}.png", [x, y], scale, ART)
    else:
        doc.cmd("layer.newFillLayer.solidColor", color=frame.background)
        doc.cmd("layer.setProps", name=BACKGROUND_COLOR)

    gap = layout.gap if frame.gap is None else frame.gap
    top_end = layout.top + _height(frame.top, layout, gap)
    bottom_start = layout.bottom - _height(frame.bottom, layout, gap)
    for texts, start in ((frame.top, layout.top), (frame.bottom, bottom_start)):
        for text in texts:
            _set_text(doc, layout, text, start)
            start += _height([text], layout, gap) + gap
    used = {text.layer for text in frame.top + frame.bottom}
    for layer in layout.layers:
        if layer not in used:
            _hide(doc, layer)

    # Gradient positions run from 0 at the bottom of the frame to 1 at the top.
    def at(y: float) -> float:
        return round(1 - y / layout.height, 4)

    shade = layout.shade if frame.shade is None else frame.shade
    fade = layout.fade if frame.fade is None else frame.fade
    # The shades are black fades that keep text readable on a picture; on a colour they would show.
    if frame.background is None:
        doc.cmd("layer.select", name=SHADE_TOP)
        doc.cmd("gradient.fill.set", transparency=[[0, 0], [at(top_end + fade), 0], [at(top_end), shade], [1, shade]])
    else:
        _hide(doc, SHADE_TOP)
    if frame.background is None and frame.bottom:
        doc.cmd("layer.select", name=SHADE_BOTTOM)
        stops = [[0, shade], [at(bottom_start), shade], [at(bottom_start - fade), 0], [1, 0]]
        doc.cmd("gradient.fill.set", transparency=stops)
    else:
        _hide(doc, SHADE_BOTTOM)
    if frame.logo is not None:
        dx, dy = frame.logo
        for layer in LOGO_LAYERS:
            doc.cmd("layer.select", name=layer)
            doc.cmd("layer.setProps", visible=True)
            doc.cmd("layer.translate", dx=dx, dy=dy)
    return doc


def _hide(doc: TemplateDoc, layer: str) -> None:
    doc.cmd("layer.select", name=layer)
    doc.cmd("layer.setProps", visible=False)


def _check(frame: Frame, layout: Layout) -> None:
    if frame.background is not None:
        # PhotoCraft takes any string as a colour without an error. str(): JSON may hold a number here.
        if not re.fullmatch("#[0-9a-fA-F]{6}", str(frame.background)):
            raise ConnectorError(f"{frame.stem}: background {frame.background!r} is not a colour like #203040")
        for key in ("art", "fade", "shade"):
            if getattr(frame, key) is not None:
                raise ConnectorError(f"{frame.stem}: {key} has no effect with background, which replaces the picture")
    used: set[str] = set()
    for text in frame.top + frame.bottom:
        if text.layer not in layout.layers:
            raise ConnectorError(f"{frame.stem}: layer {text.layer} is not in the layout")
        if text.layer in used:
            raise ConnectorError(f"{frame.stem}: layer {text.layer} is used twice")
        if text.mark and text.mark not in text.text:
            raise ConnectorError(f"{frame.stem}: mark {text.mark!r} is not in the text of {text.layer}")
        used.add(text.layer)


def _height(texts: list[Text], layout: Layout, gap: int) -> int:
    lines = sum(layout.layers[text.layer].leading * (text.text.count("\n") + 1) for text in texts)
    return lines + gap * max(len(texts) - 1, 0)


def _set_text(doc: TemplateDoc, layout: Layout, text: Text, y: int) -> None:
    layer, x = layout.layers[text.layer], layout.left + text.indent
    doc.cmd("layer.select", name=text.layer)
    # The box grows with the text: a box that is too low cuts the last lines without an error.
    box = [x, y, layout.right - x, layer.leading * (text.text.count("\n") + 2)]
    doc.cmd("type.edit", text=text.text, box=box)
    doc.cmd("type.setStyle", variations=layer.axes, **({"color": text.color} if text.color else {}))
    if text.mark:
        start = text.text.index(text.mark)
        span = [start, start + len(text.mark)]
        doc.cmd("type.setStyle", range=span, variations=layer.mark_axes, color=layout.mark_color)


def build(frame: Frame, layout: Layout, folder: Path) -> None:
    """Write <stem>.psd and <stem>.png into the story folder and the JPEG to post into its posts folder."""
    png, jpg = folder / f"{frame.stem}.png", folder / layout.posts_folder / f"{frame.stem}.jpg"
    document(frame, layout, folder).save(png)
    jpg.parent.mkdir(exist_ok=True)
    ffmpeg = ["ffmpeg", "-v", "error", "-y", "-i", str(png), "-pix_fmt", "yuvj444p", "-q:v", "2", str(jpg)]
    execute(ffmpeg, "ffmpeg")
    AppLogger.info(f"built {frame.stem}")


def build_story(folder: Path, layout_path: Path, ids: Sequence[str] = (), *, posts_folder: str | None = None) -> None:
    """Build the frames of <folder>/story.json, four at a time; `ids` limits it to these frames.

    `posts_folder` names the folder of the JPEGs instead of the layout's.
    """
    layout, frames = load_layout(layout_path, posts_folder=posts_folder), load_frames(folder / "story.json")
    unknown = set(ids) - {frame.id for frame in frames}
    if unknown:
        raise ConnectorError(f"{folder / 'story.json'} has no frame {', '.join(sorted(unknown))}")
    wanted = [frame for frame in frames if not ids or frame.id in ids]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda frame: build(frame, layout, folder), wanted))
