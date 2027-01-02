import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from photocraft_connector import cli, headlines, story
from photocraft_connector.errors import ConnectorError


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "headlines.json"
    path.write_text('{"beats": [{"headline": "One"}]}', encoding="utf-8")
    return path


def test_headlines_prints_the_result(
    source: Path, fixtures: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: dict[str, Any] = {}

    def render_all(style: Any, beats: Any, out_dir: Any, base_dir: Any, only: Any) -> dict[str, Any]:
        seen.update(beats=beats, out_dir=out_dir, base_dir=base_dir, only=only)
        return {"base": "base.png", "beats": []}

    monkeypatch.setattr(headlines, "render_all", render_all)
    args = ["headlines", str(source), "--style", str(fixtures / "style.json"), "--out", "out", "--only", "1,3"]
    assert cli.main(args) == 0
    assert json.loads(capsys.readouterr().out) == {"base": "base.png", "beats": []}
    assert seen == {"beats": [{"headline": "One"}], "out_dir": "out", "base_dir": source.parent, "only": {1, 3}}


@pytest.mark.parametrize("option, name", [([], None), (["--posts-folder", "instagram"], "instagram")])
def test_story_arguments(
    option: list[str], name: str | None, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    seen: list[Any] = []
    monkeypatch.setattr(story, "build_story", lambda *args, **options: seen.extend([*args, options]))
    assert cli.main(["story", "folder", "--layout", "layout.json", *option, "05", "07"]) == 0
    assert seen == [Path("folder"), Path("layout.json"), ["05", "07"], {"posts_folder": name}]
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["headlines", "a.json", "--out", "x"],
        ["headlines", "a.json", "--style", "s.json"],
        ["headlines", "a.json", "--style", "s.json", "--out", "x", "--only", "one"],
        ["story", "folder"],
    ],
)
def test_usage_errors_exit_with_2(args: list[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(args)
    assert stop.value.code == 2


def test_expected_failure_exits_with_1(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    def fail(*args: Any, **options: Any) -> None:
        raise ConnectorError("the reason")

    monkeypatch.setattr(story, "build_story", fail)
    with caplog.at_level(logging.ERROR):
        assert cli.main(["story", "folder", "--layout", "layout.json"]) == 1
    assert "the reason" in caplog.text


@pytest.mark.parametrize(
    "style, message", [(None, "not found"), ("{", "not valid JSON"), ("[]", "JSON object"), ("{}", "panel")]
)
def test_invalid_style(
    style: str | None, message: str, source: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "style.json"
    if style is not None:
        path.write_text(style, encoding="utf-8")
    assert cli.main(["headlines", str(source), "--style", str(path), "--out", str(tmp_path / "out")]) == 1
    assert message in caplog.text


def test_import_has_no_side_effect_in_isolated_mode() -> None:
    code = "import photocraft_connector.cli, photocraft_connector.banner, logging; assert not logging.root.handlers"
    done = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
