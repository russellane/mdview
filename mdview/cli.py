"""Command line interface."""

import os
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import webview
from libcli import BaseCLI

from mdview.renderer import GITHUB_CSS_DARK, GITHUB_CSS_LIGHT, create_html_document

if sys.platform == "darwin":
    # pyobjc; installed with pywebview on macOS.
    from AppKit import NSBundle

__all__ = ["MdviewCLI"]

# A step in the history: a file (None: stdin), and how far down it was scrolled.
_Place = tuple[Path | None, int]


class MdviewCLI(BaseCLI):
    """Command line interface."""

    config = {
        "dist-name": "rlane-mdview",
    }

    def init_parser(self) -> None:
        """Initialize argument parser."""

        self.parser = self.ArgumentParser(
            prog=__package__,
            description="Display Markdown files with GitHub-style formatting",
        )

    def add_arguments(self) -> None:
        """Add arguments to parser."""

        self.parser.add_argument(
            "file",
            nargs="?",
            default="-",
            help="Path to the Markdown file to display (default: stdin)",
        )
        theme_group = self.parser.add_mutually_exclusive_group()
        theme_group.add_argument(
            "--light",
            action="store_true",
            help="Use light mode theme",
        )
        theme_group.add_argument(
            "--dark",
            action="store_true",
            help="Use dark mode theme (default)",
        )

    def main(self) -> None:
        """Command line interface entry point (method)."""

        if self.options.file == "-":
            md_path: Path | None = None
        else:
            md_path = Path(self.options.file)
            if not md_path.exists():
                print(f"Error: File not found: {md_path}", file=sys.stderr)
                sys.exit(1)
        window_title = _window_title(md_path)

        if sys.platform == "darwin":
            _name_dock_icon(window_title, self.argv if self.argv is not None else sys.argv[1:])

        self._stdin = sys.stdin.read() if md_path is None else ""
        self._css = GITHUB_CSS_LIGHT if self.options.light else GITHUB_CSS_DARK
        # Where back and forward go, nearest last.
        self._back: list[_Place] = []
        self._forward: list[_Place] = []
        # pywebview calls each `_Api` method on a thread of its own.
        self._lock = threading.Lock()
        self._window: webview.Window | None = None
        self._open(md_path)
        html_document = self._render()

        if sys.platform == "darwin":
            _set_macos_app_name("mdview")

        self._window = webview.create_window(
            window_title,
            html=html_document,
            width=1000,
            height=800,
            js_api=_Api(self),
        )
        webview.start()

    def reload(self, scroll_y: int = 0) -> str:
        """Re-read the Markdown file (if not stdin) and return the new HTML document."""

        with self._lock:
            self._read()
            return self._render(scroll_y)

    def follow(self, href: str, scroll_y: int = 0) -> dict[str, Any] | None:
        """Follow a link clicked at `scroll_y`.

        A "#anchor", or a Markdown file (with or without one), is shown in this window, as a
        step that back undoes. Anything else opens outside mdview (a web link in the
        browser), and this returns None. Otherwise it returns as `_go` does.
        """

        url = urlparse(href)
        if url.scheme not in ("", "file"):
            webbrowser.open(href)
            return None
        anchor = unquote(url.fragment)
        path: Path | None
        with self._lock:
            if url.path:
                path = Path(unquote(url.path)).expanduser()
                if not path.is_absolute():
                    path = self._base_dir / path
                if path.suffix.lower() not in (".md", ".markdown") or not path.is_file():
                    if path.exists():
                        webbrowser.open(path.as_uri())
                    else:
                        print(f"Error: File not found: {path}", file=sys.stderr)
                    return None
            elif anchor:
                path = self._md_path
            else:
                return None
            self._back.append((self._md_path, scroll_y))
            self._forward.clear()
            return self._go(path, 0, anchor)

    def back(self, scroll_y: int = 0) -> dict[str, Any]:
        """Go back a step from this place, scrolled to `scroll_y`; return as `_go` does."""

        return self._step(self._back, self._forward, scroll_y)

    def forward(self, scroll_y: int = 0) -> dict[str, Any]:
        """Go forward a step from this place, scrolled to `scroll_y`; return as `_go` does."""

        return self._step(self._forward, self._back, scroll_y)

    def _step(self, source: list[_Place], dest: list[_Place], scroll_y: int) -> dict[str, Any]:
        """Go to the nearest place in `source`, leaving this one in `dest`."""

        with self._lock:
            if not source:
                return self._go(self._md_path, scroll_y)
            path, y = source.pop()
            dest.append((self._md_path, scroll_y))
            return self._go(path, y)

    def _go(self, md_path: Path | None, scroll_y: int, anchor: str = "") -> dict[str, Any]:
        """Show `md_path` (None: stdin) at `anchor` if found, else scrolled to `scroll_y`.

        Return {"html": document}, for javascript to swap in; or, when `md_path` is the file
        showing, where to scroll in this document, and whether back and forward can go:
        {"y": scroll_y, "anchor": anchor, "back": bool, "forward": bool}.
        """

        if _same_file(md_path, self._md_path):
            return {
                "y": scroll_y,
                "anchor": anchor,
                "back": bool(self._back),
                "forward": bool(self._forward),
            }
        self._open(md_path)
        return {"html": self._render(scroll_y, anchor)}

    def _open(self, md_path: Path | None) -> None:
        """Make `md_path` (None: stdin) the file showing, and read it."""

        self._md_path = md_path
        self._title = md_path.name if md_path else "stdin"
        self._base_dir = md_path.resolve().parent if md_path else Path.cwd()
        self._md_content = self._stdin if md_path is None else ""
        self._read()
        if self._window is not None:
            self._window.set_title(_window_title(md_path))

    def _read(self) -> None:
        """Re-read the Markdown file (if not stdin)."""

        if self._md_path is not None:
            try:
                self._md_content = self._md_path.read_text(encoding="utf-8")
            except OSError as err:
                print(f"Error: {err}", file=sys.stderr)

    def _render(self, scroll_y: int = 0, anchor: str = "") -> str:
        """Return the HTML document for the file showing."""

        return create_html_document(
            self._md_content,
            title=self._title,
            css=self._css,
            scroll_y=scroll_y,
            base_dir=self._base_dir,
            can_back=bool(self._back),
            can_forward=bool(self._forward),
            anchor=anchor,
        )


class _Api:
    """Methods exposed to javascript as `window.pywebview.api`."""

    def __init__(self, cli: MdviewCLI) -> None:
        # Private attribute; pywebview does not expose (or recurse into) `_` names.
        self._cli = cli

    def reload(self, scroll_y: int = 0) -> str:
        """Return the reloaded document; javascript swaps it in."""

        return self._cli.reload(scroll_y)

    def follow(self, href: str, scroll_y: int = 0) -> dict[str, Any] | None:
        """Follow a clicked link; see `MdviewCLI.follow`."""

        return self._cli.follow(href, scroll_y)

    def back(self, scroll_y: int = 0) -> dict[str, Any]:
        """Go back a step; see `MdviewCLI.back`."""

        return self._cli.back(scroll_y)

    def forward(self, scroll_y: int = 0) -> dict[str, Any]:
        """Go forward a step; see `MdviewCLI.forward`."""

        return self._cli.forward(scroll_y)


def _window_title(md_path: Path | None) -> str:
    """Return the window title for `md_path` (None: stdin)."""

    return f"mdview - {md_path.resolve() if md_path else 'stdin'}"


def _same_file(a: Path | None, b: Path | None) -> bool:
    """Return whether `a` and `b` (None: stdin) are the same file."""

    if a is None or b is None:
        return a is b
    return a.resolve() == b.resolve()


def _name_dock_icon(name: str, argv: list[str]) -> None:
    """Make the Dock tooltip show `name` instead of "Python".

    The Dock names a running Python after its app bundle on disk (Python.app), ignoring any
    name set at runtime, but names an executable outside any bundle after its file, and
    gives it that file's icon (the Markdown document icon, for a name ending in ".md"). So
    run mdview again from a copy of the interpreter named `name`, wait for it, and exit.
    A file name can't hold "/", but the Dock (like Finder) shows a ":" in one as "/".
    """

    bundle = NSBundle.mainBundle()
    if not bundle.bundlePath().endswith(".app"):
        # Not inside Python.app (as in the re-run); the Dock already names this executable.
        return

    with tempfile.TemporaryDirectory(prefix="mdview-") as tmp:
        exe = Path(tmp, name.replace("/", ":"))
        try:
            shutil.copy2(bundle.executablePath(), exe)
            # The interpreter finds mdview's virtualenv from this, as from Python's own
            # bin/python3 launcher.
            env = os.environ | {"__PYVENV_LAUNCHER__": sys.executable}
            # -I: keep the current directory off sys.path, as when run as the `mdview` script.
            status = subprocess.call([exe, "-I", "-m", "mdview", *argv], env=env)
        except OSError:
            return  # Show the window from this process, named "Python".
    sys.exit(status)


def _set_macos_app_name(name: str) -> None:
    """Show `name` as the app's menu bar name, and in its About, Hide and Quit items."""

    # Must run before `webview.start`, which builds that menu, from CFBundleName.
    bundle = NSBundle.mainBundle()
    info = bundle.localizedInfoDictionary() or bundle.infoDictionary()
    info["CFBundleName"] = name


def main(args: list[str] | None = None) -> None:
    """Command line interface entry point (function)."""

    MdviewCLI(args).main()
