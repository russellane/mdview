"""Command line interface."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import webview
from libcli import BaseCLI

from mdview.renderer import GITHUB_CSS_DARK, GITHUB_CSS_LIGHT, create_html_document

if sys.platform == "darwin":
    # pyobjc; installed with pywebview on macOS.
    from AppKit import NSBundle

__all__ = ["MdviewCLI"]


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
            self._md_path: Path | None = None
            title = "stdin"
        else:
            self._md_path = Path(self.options.file)
            if not self._md_path.exists():
                print(f"Error: File not found: {self._md_path}", file=sys.stderr)
                sys.exit(1)
            title = self._md_path.name
        window_title = f"mdview - {self._md_path.resolve() if self._md_path else title}"

        if sys.platform == "darwin":
            _name_dock_icon(window_title, self.argv if self.argv is not None else sys.argv[1:])

        if self._md_path is None:
            self._md_content = sys.stdin.read()
        else:
            self._md_content = self._md_path.read_text(encoding="utf-8")

        self._title = title
        self._base_dir = self._md_path.resolve().parent if self._md_path else Path.cwd()
        self._css = GITHUB_CSS_LIGHT if self.options.light else GITHUB_CSS_DARK
        html_document = create_html_document(
            self._md_content, title=title, css=self._css, base_dir=self._base_dir
        )

        if sys.platform == "darwin":
            _set_macos_app_name("mdview")

        webview.create_window(
            window_title,
            html=html_document,
            width=1000,
            height=800,
            js_api=_Api(self),
        )
        webview.start()

    def reload(self, scroll_y: int = 0) -> str:
        """Re-read the Markdown file (if not stdin) and return the new HTML document."""

        if self._md_path is not None:
            try:
                self._md_content = self._md_path.read_text(encoding="utf-8")
            except OSError as err:
                print(f"Error: {err}", file=sys.stderr)
        return create_html_document(
            self._md_content,
            title=self._title,
            css=self._css,
            scroll_y=scroll_y,
            base_dir=self._base_dir,
        )


class _Api:
    """Methods exposed to javascript as `window.pywebview.api`."""

    def __init__(self, cli: MdviewCLI) -> None:
        # Private attribute; pywebview does not expose (or recurse into) `_` names.
        self._cli = cli

    def reload(self, scroll_y: int = 0) -> str:
        """Return the reloaded document; javascript swaps it in."""

        return self._cli.reload(scroll_y)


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
