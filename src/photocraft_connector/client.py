"""Build a layered PSD and its PNG with photocraft-cli: text is a Type layer, the PSD is the source.

    doc = Doc(1920, 1080)
    doc.cmd("type.create", x=80, y=360, text="Hello", name="Title", font="Roboto", fontStyle="Bold", size=96)
    doc.save("overlays/title.png")        # writes overlays/title.psd and overlays/title.png

The commands, their parameters and the known limits are in
D:\\GIT\\BenjaminKobjolke\\graphics-helper\\docs\\PHOTOCRAFT.md.
"""

import json
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from photocraft_connector.errors import ConnectorError
from photocraft_connector.settings import Settings

CLI = Settings().photocraft_cli


def execute(args: list[str], name: str) -> str:
    """Run a program and return its stdout; `name` is what the error calls it."""
    try:
        done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL)
    except FileNotFoundError as error:
        raise ConnectorError(f"{name} not found: {args[0]}") from error
    if done.returncode:
        raise ConnectorError(f"{name} failed: {(done.stdout + done.stderr)[-800:]}")
    return done.stdout


def call(args: list[str]) -> str:
    if not CLI.is_file():
        raise ConnectorError(f"PhotoCraft not found: {CLI}")
    return execute([str(CLI), *args], f"photocraft-cli {args[0]}")


def run(args: list[str]) -> list[dict[str, Any]]:
    """Run photocraft-cli; the JSON result of every command, in order."""
    return [json.loads(line)["result"] for line in call(args).splitlines() if line.startswith('{"command"')]


def kinds(psd: str | Path) -> dict[str, str]:
    """{layer name: kind} of a saved PSD, to check that a text is still a Type layer."""
    found: dict[str, str] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "name" in node and "kind" in node:
                found[node["name"]] = node["kind"]
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(json.loads(call(["info", "--compact", str(psd)])))
    return found


class Doc:
    """A new document and the commands that build it. Name every layer: ids change when a PSD is reopened."""

    def __init__(self, width: int, height: int, background: str = "transparent") -> None:
        self.source = ["--new", json.dumps({"width": width, "height": height, "background": background})]
        self.commands: list[tuple[str, dict[str, Any]]] = []

    def cmd(self, command: str, /, **params: Any) -> None:
        self.commands.append((command, params))

    def place(self, picture: Path, center: Sequence[float], scale: float = 100, name: str | None = None) -> None:
        """Place a picture as a pixel layer; without a name it is only good for measuring."""
        self.cmd("file.placeEmbedded", path=picture.as_posix(), center=[*center], scale=scale, smartObject=False)
        if name:
            self.cmd("layer.setProps", name=name)

    def args(self) -> list[str]:
        args = ["run", *self.source]
        for command, params in self.commands:
            args += ["--cmd", command, "--params", json.dumps(params, ensure_ascii=False)]
        return args

    def measure(self) -> list[dict[str, Any]]:
        """Run the commands without saving: their results, e.g. the bounds of a Type layer."""
        return run(self.args())

    def save(self, png: str | Path) -> list[dict[str, Any]]:
        """Write <png> and the PSD beside it; the PNG is exported from the saved PSD."""
        png = Path(png)
        png.parent.mkdir(parents=True, exist_ok=True)
        psd = png.with_suffix(".psd")
        results = run([*self.args(), "--out", str(psd)])
        run(["convert", str(psd), str(png)])
        return results


class TemplateDoc(Doc):
    """A document that starts from an existing PSD."""

    def __init__(self, template: str | Path) -> None:
        self.source = [str(template)]
        self.commands = []
