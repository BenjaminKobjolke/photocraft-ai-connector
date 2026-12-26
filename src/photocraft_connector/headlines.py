"""Render the headline panel states to full-frame transparent PNGs with PhotoCraft, each with its PSD.

Writes base.png (the static panel card) and beat_NN.png (headline and optional image) at the canvas size of the
style, and the layered PSD beside each: the texts are Type layers. A render overwrites both files, so a change made
by hand in a PSD is lost on the next render. Image paths of the beats are relative to `base_dir` unless absolute.
"""

import struct
from pathlib import Path
from typing import Any, TypedDict

from photocraft_connector.client import Doc
from photocraft_connector.errors import ConnectorError

# Chrome set these panels first and finished videos keep its picture, so the texts stand where it put them. It centres
# a line in its line height by Segoe UI's ascent and descent (1.079 + 0.251 em); PhotoCraft puts the first baseline of
# a text box 0.742 em under the box top (measured: the bottom of an "H").
# shortcut: Segoe UI's numbers, measure again when style.json names another font.
ASCENT, CONTENT, BOX_BASELINE = 1.079, 1.33, 0.742
FACT_LINE = 1.15  # line height of the fact, in em

Style = dict[str, Any]
Beat = dict[str, Any]
Size = tuple[float, float]
Area = tuple[float, float, float, float]


class RenderedBeat(TypedDict):
    number: int
    png: str


class Rendered(TypedDict):
    base: str
    beats: list[RenderedBeat]


def baseline(line_height: float) -> float:
    """em from the top of a line to its baseline."""
    return (line_height - CONTENT) / 2 + ASCENT


def line_px(head: dict[str, Any]) -> float:
    """Line height of the headline in px, not rounded."""
    height: float = head["fontSize"] * head["lineHeight"]
    return height


def content(style: Style, beat: Beat) -> Area:
    """(left, top, width, bottom) of what stands under the accent bar, inside the card's border and padding."""
    panel = style["panel"]
    side = panel["image"].get("side", 0) if beat.get("image") else 0  # px: the image fills the card's right end
    left = panel["x"] + panel["borderWidth"] + panel["padding"]
    top = panel["y"] + panel["borderWidth"] + panel["padding"]
    return (
        left,
        top + panel["accent"]["height"] + panel["accent"]["gap"],
        panel["width"] - 2 * panel["padding"] - side,
        top + panel["height"] - 2 * panel["padding"],
    )


def text(doc: Doc, name: str, words: str, look: dict[str, Any], **where: Any) -> None:
    doc.cmd(
        "type.create",
        text=words,
        name=name,
        fontStyle=look["fontStyle"],
        size=look["fontSize"],
        color=look["color"],
        **where,
    )


def headline(doc: Doc, style: Style, beat: Beat) -> None:
    head = style["panel"]["headline"]
    left, top, width, _ = content(style, beat)
    size, leading = head["fontSize"], line_px(head)
    box_top = round(top + (baseline(head["lineHeight"]) - BOX_BASELINE) * size, 2)
    # A box lower than its text cuts the last lines without an error: that is the limit of maxLines.
    box = [left, box_top, width, round(head["maxLines"] * leading)]
    words = beat.get("headline", "")
    text(doc, "Headline", words, head, font=head["fontFamily"], x=left, y=top, leading=round(leading, 2), box=box)


def picture_of(beat: Beat, base_dir: str | Path = ".") -> Path | None:
    if not beat.get("image"):
        return None
    picture = Path(base_dir, beat["image"])  # an absolute image path replaces base_dir
    if not picture.is_file():
        raise ConnectorError(f"image not found: {picture}")
    return picture.resolve()


def measure(style: Style, beat: Beat, picture: Path | None = None) -> tuple[int, Size | None]:
    """What only PhotoCraft knows before the layout can be set: (lines of the headline, (width, height) of the
    picture)."""
    head = style["panel"]["headline"]
    doc = Doc(style["canvas"]["width"], style["canvas"]["height"])
    headline(doc, style, beat)
    if picture:
        doc.place(picture, [0, 0])
    results = doc.measure()
    _, top, _, bottom = results[0]["bounds"]
    # The bounds are those of the ink: the last line counts with less than its line height.
    lines = min(head["maxLines"], max(1, round((bottom - top) / line_px(head) + 0.2)))
    if not picture:
        return lines, None
    left, top, right, bottom = results[1]["bounds"]
    return lines, (right - left, bottom - top)


def layers(
    style: Style, beat: Beat | None = None, lines: int = 1, picture: Path | None = None, size: Size | None = None
) -> Doc:
    """The document of one state: the card and its accent bar, and for a beat the headline, the fact, the step counter
    and the image. `lines` and `size` come from measure(); what stands below the headline starts under its lines."""
    panel, canvas = style["panel"], style["canvas"]
    accent, head, image = panel["accent"], panel["headline"], panel["image"]
    border, pad, family = panel["borderWidth"], panel["padding"], head["fontFamily"]
    doc = Doc(canvas["width"], canvas["height"])
    doc.cmd(
        "shape.create",
        kind="roundedRect",
        rect=[panel["x"], panel["y"], panel["width"], panel["height"]],
        radii=panel["radius"],
        fill=panel["background"],
        stroke={"width": border, "color": panel["border"], "align": "inside"},
        name="Card",
    )
    inner = (panel["x"] + border, panel["y"] + border, panel["width"] - 2 * border, panel["height"] - 2 * border)
    doc.cmd(
        "shape.create",
        kind="roundedRect",
        rect=[inner[0] + pad, inner[1] + pad, accent["width"], accent["height"]],
        radii=accent["radius"],
        fill=accent["color"],
        stroke=None,
        name="Accent",
    )
    if beat is None:
        return doc
    left, y, width, bottom = content(style, beat)
    headline(doc, style, beat)
    y += lines * line_px(head)
    fact = panel.get("fact")
    if beat.get("fact") and fact:  # the number or short fact the scene is about, under the headline
        y += fact["marginTop"]
        text(
            doc, "Fact", beat["fact"], fact, font=family, x=left, y=round(y + baseline(FACT_LINE) * fact["fontSize"], 2)
        )
        y += FACT_LINE * fact["fontSize"]
    steps = panel.get("steps")
    if beat.get("step") and beat.get("steps") and steps:  # "3 / 10" at the card's top right
        right, line = inner[0] + inner[2] - pad, round(inner[1] + pad + (ASCENT - 0.45) * steps["fontSize"], 2)
        text(doc, "Steps", f"{beat['step']} / {beat['steps']}", steps, font=family, align="right", x=right, y=line)
    if picture and size:
        rect, radii, fill = image_frame(panel, inner, (left, y, width, bottom))
        doc.cmd("shape.create", kind="roundedRect", rect=rect, radii=radii, fill=fill, stroke=None, name="Image Frame")
        scale = (max if image["fit"] == "cover" else min)(rect[2] / size[0], rect[3] / size[1])
        doc.place(picture, [rect[0] + rect[2] / 2, rect[1] + rect[3] / 2], round(scale * 100, 3), "Image")
        doc.cmd("layer.createClippingMask")
        if not image.get("side"):
            edge = {"width": image["borderWidth"], "color": image["border"], "align": "inside"}
            doc.cmd(
                "shape.create", kind="roundedRect", rect=rect, radii=radii, fill=None, name="Image Border", stroke=edge
            )
    return doc


def image_frame(panel: dict[str, Any], inner: Area, below: Area) -> tuple[list[float], Any, str]:
    """(rect, radii, fill) of the picture's frame. `inner` is the card inside its border as (left, top, width, height),
    `below` the space under the texts as (left, top, width, bottom)."""
    image = panel["image"]
    if image.get("side"):  # the card's right end, inside its border and round with it
        corner = panel["radius"] - panel["borderWidth"]
        rect = [inner[0] + inner[2] - image["side"], inner[1], image["side"], inner[3]]
        return rect, [0, corner, corner, 0], panel["background"]
    left, top, width, bottom = below  # the rest of the card under the texts
    rect = [left, round(top + image["marginTop"]), width, round(bottom - top - image["marginTop"])]
    return rect, image["radius"], image["background"]


def png_size(path: str | Path) -> tuple[int, int]:
    with open(path, "rb") as handle:
        head = handle.read(24)
    if len(head) != 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ConnectorError(f"{path} is not a PNG")
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def save(doc: Doc, out: str | Path, style: Style) -> Path:
    out = Path(out)
    out.unlink(missing_ok=True)
    doc.save(out)
    expected = style["canvas"]["width"], style["canvas"]["height"]
    size = png_size(out)
    if size != expected:
        raise ConnectorError(f"{out} is {size[0]}x{size[1]}, expected {expected[0]}x{expected[1]}")
    return out


def render_base(style: Style, out: str | Path) -> Path:
    return save(layers(style), out, style)


def render_beat(style: Style, beat: Beat, out: str | Path, base_dir: str | Path = ".") -> Path:
    picture = picture_of(beat, base_dir)
    # Only what stands below the headline needs its lines.
    lines, size = measure(style, beat, picture) if picture or beat.get("fact") else (1, None)
    return save(layers(style, beat, lines, picture, size), out, style)


def render_all(
    style: Style, beats: list[Beat], out_dir: str | Path, base_dir: str | Path = ".", only: set[int] | None = None
) -> Rendered:
    """Render base.png and beat_NN.png for every beat; `only` is a set of 1-based beat numbers."""
    out_dir = Path(out_dir)
    base = render_base(style, out_dir / "base.png")
    rendered: list[RenderedBeat] = []
    for number, beat in enumerate(beats, start=1):
        if only is not None and number not in only:
            continue
        target = out_dir / f"beat_{number:02d}.png"
        render_beat(style, beat, target, base_dir=base_dir)
        rendered.append({"number": number, "png": str(target)})
    return {"base": str(base), "beats": rendered}
