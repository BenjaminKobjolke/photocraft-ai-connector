"""The brand banner of a vertical short: title and kicker at the bottom, the logo at the top.

The subject of a picture is laid into the banner, bottom right below the title; only that cutout needs Pillow.
"""

import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageFilter

from photocraft_connector.client import Doc
from photocraft_connector.errors import ConnectorError

WIDTH, HEIGHT = 1080, 1920
SAFE_BOTTOM = 340  # px the apps lay their own buttons and texts over
MARGIN = 80
PANEL = {
    "color": "#237e7f",
    "top": 1240,
    "kickerColor": "#e4f1ea",
    "titleColor": "#ffffff",
    "titleSize": 86,
    "logoScale": 0.3,
    "font": "Roboto",
    "fontStyle": "Bold",
}
# em from the top of a line to its baseline: Pillow set these banners first and hung every text by its ascender.
# shortcut: Roboto's number, measure again when a plan names another font.
ASCENT = 0.928


def subject(art: Path, output: Path) -> tuple[int, int, int] | None:
    """Cut the subject out of the picture `art` into `output`: (width, height, pad), pad 0 for a transparent picture."""
    picture = Image.open(art).convert("RGBA")
    alpha = picture.getchannel("A")
    if alpha.point(lambda v: 255 if v < 255 else 0).getbbox():  # made with a transparent background
        box, pad = alpha.point(lambda v: 255 if v > 8 else 0).getbbox(), 0
    else:  # on a plain colour: what differs from the top left corner, with soft edges
        colours = picture.convert("RGB")
        ground = Image.new("RGB", picture.size, colours.getpixel((5, 5)))
        difference = ImageChops.difference(colours, ground).convert("L")
        box, pad = difference.point(lambda v: 255 if v > 40 else 0).getbbox(), 50
    if not box:
        return None
    left, top = max(0, box[0] - pad), max(0, box[1] - pad)
    cut = picture.crop((left, top, min(picture.width, box[2] + pad), min(picture.height, box[3] + pad)))
    if pad:
        edge = round(pad * 0.6)
        mask = Image.new("L", cut.size, 0)
        mask.paste(255, (edge, edge, cut.width - edge, cut.height - edge))
        cut.putalpha(mask.filter(ImageFilter.GaussianBlur(edge / 2)))
    cut.save(output)
    return cut.width, cut.height, pad


def panel(look: dict[str, Any], kicker: str, title: str, output: Path, art: Path) -> None:
    """Transparent 1080x1920 frame and its PSD beside it: the logo top right, a flat banner from `top` down with kicker,
    title and picture. Kicker and title are Type layers; only the picture's cutout is made with Pillow."""
    look = {**PANEL, **look}
    if look["font"].lower().endswith((".ttf", ".otf")):
        raise ConnectorError(
            'panel.font is a font family now ("Roboto"), with panel.fontStyle for the face ("Bold"): ' + look["font"]
        )
    top, y, face = look["top"], look["top"] + 56, {"font": look["font"], "fontStyle": look["fontStyle"]}

    def headline(doc: Doc, size: int) -> None:
        # The first line's top is 58 px under the kicker's, the lines 1.068 em apart.
        doc.cmd(
            "type.create",
            x=MARGIN,
            y=round(y + 58 + ASCENT * size, 2),
            text=title,
            name="Title",
            size=size,
            leading=round((ASCENT + 0.14) * size, 2),
            color=look["titleColor"],
            **face,
        )

    def measured(size: int) -> list[list[float]]:
        doc = Doc(WIDTH, HEIGHT)
        headline(doc, size)
        if look.get("logo"):
            doc.place(Path(look["logo"]), [0, 0])
        return [result["bounds"] for result in doc.measure()]

    size = look["titleSize"]
    (left, _, right, below), *logo = measured(size)
    if right - left > WIDTH - 2 * MARGIN:  # the width of a text grows with its size
        size = int(size * (WIDTH - 2 * MARGIN) / (right - left))
        (_, _, _, below), *logo = measured(size)
    if below > HEIGHT - SAFE_BOTTOM:
        raise ConnectorError(
            f'The title "{title}" reaches into the bottom {SAFE_BOTTOM} px; shorten it or lower titleSize'
        )
    doc = Doc(WIDTH, HEIGHT)
    rect = [0, top, WIDTH, HEIGHT - top]
    doc.cmd("shape.create", kind="rect", rect=rect, fill=look["color"], stroke=None, name="Banner")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        cutout = Path(tmp) / "subject.png"
        found = subject(art, cutout) if art.exists() else None
        if found:  # its subject goes bottom right below the title
            width, height, pad = found
            fit = min(1, (WIDTH - 420 - (0 if pad else 40)) / width, (HEIGHT - below - (8 if pad else 50)) / height)
            right, bottom = (WIDTH, HEIGHT) if pad else (WIDTH - 40, HEIGHT - 20)
            center = [right - width * fit / 2, bottom - height * fit / 2]
            doc.place(cutout, center, round(fit * 100, 3), "Art")
        if logo:
            scale = look["logoScale"]
            logo_width, logo_height = (logo[0][2] - logo[0][0]) * scale, (logo[0][3] - logo[0][1]) * scale
            center = [WIDTH - 60 - logo_width / 2, 70 + logo_height / 2]
            doc.place(Path(look["logo"]), center, scale * 100, "Logo")
        doc.cmd(
            "type.create",
            x=MARGIN,
            y=round(y + ASCENT * 34, 2),
            text=kicker.upper(),
            name="Kicker",
            size=34,
            tracking=200,
            color=look["kickerColor"],
            **face,
        )
        headline(doc, size)
        doc.save(output)
