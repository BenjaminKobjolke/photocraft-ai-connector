import json
import sys
from pathlib import Path

import pytest

from photocraft_connector import client
from photocraft_connector.errors import ConnectorError


def test_args_keep_umlauts_and_quotes() -> None:
    doc = client.Doc(64, 64)
    doc.cmd("type.create", x=4, y=40, text="Ä „a“", name="Title", size=20)
    args = doc.args()
    assert args[:2] == ["run", "--new"]
    assert json.loads(args[2]) == {"width": 64, "height": 64, "background": "transparent"}
    assert args[3:6] == ["--cmd", "type.create", "--params"]
    assert "Ä „a“" in args[6] and json.loads(args[6])["text"] == "Ä „a“"


def test_template_doc_opens_the_psd() -> None:
    doc = client.TemplateDoc(Path("scene.psd"))
    doc.cmd("layer.select", name="Hero")
    assert doc.args() == ["run", "scene.psd", "--cmd", "layer.select", "--params", '{"name": "Hero"}']


def test_missing_photocraft(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(client, "CLI", tmp_path / "none.exe")
    with pytest.raises(ConnectorError, match="PhotoCraft not found"):
        client.call(["info"])


def test_failed_program_keeps_the_end_of_its_output() -> None:
    script = "import sys; print('x' * 2000 + 'the reason'); sys.exit(3)"
    with pytest.raises(ConnectorError) as error:
        client.execute([sys.executable, "-c", script], "tool")
    message = str(error.value)
    assert message.startswith("tool failed: x") and "the reason" in message
    assert len(message) == len("tool failed: ") + 800


def test_missing_program() -> None:
    with pytest.raises(ConnectorError, match="tool not found"):
        client.execute(["no-such-program-here"], "tool")
