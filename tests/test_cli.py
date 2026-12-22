"""Tests for mdview's back/forward navigation."""

import io
import json
import re
from pathlib import Path
from typing import Any

import pytest

from mdview import cli as cli_module
from mdview.cli import MdviewCLI


class _Window:
    """Stand-in for the pywebview window."""

    def __init__(self, title: str, **_: Any) -> None:
        self.title = title

    def set_title(self, title: str) -> None:
        self.title = title


def _nav(doc: str) -> Any:
    match = re.search(r"var nav = (\{.*?\});", doc)
    assert match
    return json.loads(match.group(1))


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    urls: list[str] = []
    monkeypatch.setattr(cli_module, "_name_dock_icon", lambda *_: None)
    monkeypatch.setattr(cli_module, "_set_macos_app_name", lambda *_: None)
    monkeypatch.setattr(cli_module.webview, "create_window", _Window)
    monkeypatch.setattr(cli_module.webview, "start", lambda: None)
    monkeypatch.setattr(cli_module.webbrowser, "open", urls.append)
    return urls


@pytest.fixture
def viewer(tmp_path: Path, opened: list[str]) -> MdviewCLI:
    (tmp_path / "a.md").write_text("# A\n")
    (tmp_path / "b.md").write_text("# B\n\n## two\n")
    (tmp_path / "notes.txt").write_text("notes\n")
    cli = MdviewCLI([str(tmp_path / "a.md")])
    cli.main()
    return cli


def _title(cli: MdviewCLI) -> str:
    window = cli._window
    assert isinstance(window, _Window)
    return window.title


def test_anchor_scrolls_in_place(viewer: MdviewCLI) -> None:
    assert viewer.follow("#a", 40) == {"y": 0, "anchor": "a", "back": True, "forward": False}
    assert viewer.back(500) == {"y": 40, "anchor": "", "back": False, "forward": True}
    assert viewer.forward(40) == {"y": 500, "anchor": "", "back": True, "forward": False}


def test_markdown_link_opens_here(viewer: MdviewCLI, tmp_path: Path) -> None:
    r = viewer.follow("b.md#two", 40)
    assert r is not None
    assert "<h1" in r["html"]
    assert ">B</h1>" in r["html"]
    assert _nav(r["html"]) == {"back": True, "forward": False, "anchor": "two"}
    assert _title(viewer) == f"mdview - {(tmp_path / 'b.md').resolve()}"

    r = viewer.back(300)
    assert ">A</h1>" in r["html"]
    assert "window.scrollTo(0, 40)" in r["html"]
    assert _nav(r["html"]) == {"back": False, "forward": True, "anchor": ""}
    assert _title(viewer) == f"mdview - {(tmp_path / 'a.md').resolve()}"

    r = viewer.forward(40)
    assert ">B</h1>" in r["html"]
    assert "window.scrollTo(0, 300)" in r["html"]
    assert viewer.reload(300).count(">B</h1>") == 1


def test_new_step_drops_forward(viewer: MdviewCLI) -> None:
    viewer.follow("b.md", 0)
    viewer.back(0)
    viewer.follow("#a", 0)
    assert viewer.forward(0)["forward"] is False


def test_link_to_this_file_scrolls_in_place(viewer: MdviewCLI, tmp_path: Path) -> None:
    r = viewer.follow(str(tmp_path / "a.md") + "#a", 10)
    assert r == {"y": 0, "anchor": "a", "back": True, "forward": False}


def test_nowhere_to_go(viewer: MdviewCLI) -> None:
    assert viewer.back(70) == {"y": 70, "anchor": "", "back": False, "forward": False}
    assert viewer.forward(70) == {"y": 70, "anchor": "", "back": False, "forward": False}


def test_other_links_open_outside(viewer: MdviewCLI, opened: list[str], tmp_path: Path) -> None:
    assert viewer.follow("https://example.com/", 0) is None
    assert viewer.follow("notes.txt", 0) is None
    assert opened == ["https://example.com/", (tmp_path / "notes.txt").resolve().as_uri()]
    assert viewer.back(0)["back"] is False


def test_missing_file(viewer: MdviewCLI, capsys: pytest.CaptureFixture[str]) -> None:
    assert viewer.follow("missing.md", 0) is None
    assert "File not found" in capsys.readouterr().err
    assert viewer.back(0)["back"] is False


def test_stdin_comes_back(
    opened: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "b.md").write_text("# B\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.stdin", io.StringIO("# Piped\n"))
    cli = MdviewCLI([])
    cli.main()
    assert _title(cli) == "mdview - stdin"
    r = cli.follow("b.md", 0)
    assert r is not None
    assert ">B</h1>" in r["html"]
    assert ">Piped</h1>" in cli.back(0)["html"]
    assert _title(cli) == "mdview - stdin"
