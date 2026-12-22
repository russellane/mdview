"""Tests for mdview renderer."""

import base64
import html
import json
import re
import shutil
import subprocess

import pytest

from mdview.renderer import (
    GITHUB_CSS_DARK,
    GITHUB_CSS_LIGHT,
    TABLE_SORT_SCRIPT,
    chart_blocks_to_html,
    create_html_document,
    inline_local_images,
    render_markdown,
)

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)


def test_render_markdown():
    """Verify basic Markdown rendering."""

    html = render_markdown("# Hello")
    assert "<h1" in html
    assert "Hello" in html


def test_inline_relative_image(tmp_path):
    """A relative image path is embedded as a data URI."""

    (tmp_path / "charts").mkdir()
    (tmp_path / "charts" / "a b.png").write_bytes(PNG)
    html = inline_local_images('<img alt="x" src="charts/a%20b.png" />', tmp_path)
    assert 'src="data:image/png;base64,' + base64.b64encode(PNG).decode() + '"' in html
    assert 'alt="x"' in html


def test_inline_absolute_image(tmp_path):
    """An absolute path is embedded regardless of base_dir."""

    img = tmp_path / "a.png"
    img.write_bytes(PNG)
    html = inline_local_images(f'<img src="{img}">', tmp_path / "elsewhere")
    assert "data:image/png;base64," in html


def test_inline_leaves_remote_and_missing(tmp_path):
    """Remote, data and missing sources are untouched."""

    for src in ("https://example.com/a.png", "data:image/png;base64,AAAA", "missing.png"):
        html = f'<img src="{src}">'
        assert inline_local_images(html, tmp_path) == html


def test_inline_skips_non_images(tmp_path):
    """A file that isn't an image type is not embedded."""

    (tmp_path / "notes.txt").write_text("hi")
    html = '<img src="notes.txt">'
    assert inline_local_images(html, tmp_path) == html


def test_document_embeds_images_and_sort_script(tmp_path):
    """The full document embeds local images and includes the table-sort script."""

    (tmp_path / "a.png").write_bytes(PNG)
    md = "![a](a.png)\n\n| A | B |\n|---|---|\n| x | 1 |\n"
    doc = create_html_document(md, title="t", css="", base_dir=tmp_path)
    assert "data:image/png;base64," in doc
    assert "<table>" in doc
    assert "data-mdview-sort" in doc


def _sort_dates(cells):
    """Run the table-sort script's date() on each cell in JavaScriptCore."""

    js = TABLE_SORT_SCRIPT[
        TABLE_SORT_SCRIPT.index("    var MONTHS") : TABLE_SORT_SCRIPT.index(
            "    function isTotal"
        )
    ]
    out = subprocess.run(
        [
            "osascript",
            "-l",
            "JavaScript",
            "-e",
            f"{js}JSON.stringify({json.dumps(cells)}.map(date))",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


@pytest.mark.skipif(shutil.which("osascript") is None, reason="needs macOS JavaScriptCore")
def test_table_sort_dates():
    """Date cells sort in time order; other text isn't a date."""

    in_order = [
        "Tuesday, April 7, 2026, 3:09 PM MST",
        "Sept. 5, 2026",
        "Saturday, December 19, 2026, 12:00 AM MST",
        "Saturday, December 19, 2026, 2:45 AM MST",
        "2026-12-19 11:18",
        "Saturday, December 19, 2026, 12:30 PM MST",
    ]
    values = _sort_dates(in_order)
    assert values == sorted(values)
    assert len(set(values)) == len(values)
    no_year = _sort_dates(["Tue, Feb 3", "Fri, Apr 3", "Wed, Sep 16"])
    assert no_year == sorted(no_year)
    not_dates = ["April", "March and September", "Car", "$1,234", "2026", "Apr 8 and Apr 20"]
    assert _sort_dates(not_dates) == [None] * len(not_dates)


def _sort_js(expr):
    """Evaluate `expr` after the table-sort script's num() and blank() in JavaScriptCore."""

    js = TABLE_SORT_SCRIPT[
        TABLE_SORT_SCRIPT.index("    function num") : TABLE_SORT_SCRIPT.index("    var MONTHS")
    ]
    out = subprocess.run(
        ["osascript", "-l", "JavaScript", "-e", f"{js}JSON.stringify({expr})"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


@pytest.mark.skipif(shutil.which("osascript") is None, reason="needs macOS JavaScriptCore")
def test_table_sort_dashes_are_blank():
    """A lone dash is blank, so a column of numbers and dashes still sorts by number."""

    cells = ["1,825", "925", "–", "−45", "−540", "", "—", "−", "-"]
    blanks = _sort_js(f"{json.dumps(cells)}.map(blank)")
    assert blanks == [False, False, True, False, False, True, True, True, True]
    nums = _sort_js(f"{json.dumps(cells)}.filter(function (c) {{ return !blank(c); }}).map(num)")
    assert nums == [1825, 925, -45, -540]


def test_document_without_base_dir_keeps_paths():
    """With no base_dir, image paths are left as written."""

    doc = create_html_document("![a](a.png)", title="t", css="")
    assert 'src="a.png"' in doc


def test_document_includes_search():
    """The full document includes the find bar and its context-menu entry."""

    doc = create_html_document("# hi", title="t", css="")
    assert 'id="mdview-find"' in doc
    assert 'id="mdview-find-item"' in doc
    assert 'id="mdview-find-case"' in doc


def test_document_includes_escaped_source():
    """The raw Markdown is embedded, HTML-escaped, for the view-source toggle."""

    doc = create_html_document("# hi <b>&</b>", title="t", css="")
    assert '<div id="mdview-content">' in doc
    assert 'id="mdview-source-item"' in doc
    assert "# hi &lt;b&gt;&amp;&lt;/b&gt;</pre>" in doc


def test_document_prints_light():
    """Print has a context-menu entry and always uses the light theme."""

    doc = create_html_document("# hi", title="t", css=GITHUB_CSS_DARK)
    assert 'id="mdview-print-item"' in doc
    assert f'<style media="screen">{GITHUB_CSS_DARK}</style>' in doc
    assert f'<style media="print">{GITHUB_CSS_LIGHT}</style>' in doc


def _chart_configs(text):
    return [json.loads(html.unescape(m)) for m in re.findall(r'data-config="([^"]*)"', text)]


def test_chart_block_becomes_placeholder():
    """A ```chart block becomes a div carrying its settings as JSON."""

    md = '```chart\ntype: vbar\nLabel: Ticker\ntitle: A: "B" & <C>\n```\n'
    out = chart_blocks_to_html(md)
    assert "```" not in out
    assert 'class="mdview-chart"' in out
    assert _chart_configs(out) == [{"type": "vbar", "label": "Ticker", "title": 'A: "B" & <C>'}]


def test_other_fences_untouched():
    """Only ```chart fences are converted."""

    md = "```python\nx: 1\n```\n"
    assert chart_blocks_to_html(md) == md


def test_chart_after_table_renders():
    """In a full document the placeholder follows its table and the chart script is present."""

    md = "| T | V |\n|---|---|\n| a | 1 |\n\n```chart\nvalue: V\n```\n"
    doc = create_html_document(md, title="t", css="")
    assert doc.index("<table>") < doc.index('<div class="mdview-chart"')
    assert _chart_configs(doc) == [{"value": "V"}]
    assert "mdview-sort" in doc


def _nav(doc):
    return json.loads(re.search(r"var nav = (\{.*?\});", doc).group(1))


def test_document_nav_state():
    """The back/forward buttons' state and the arrival anchor are embedded, script-safe."""

    assert _nav(create_html_document("# hi", title="t", css="")) == {
        "back": False,
        "forward": False,
        "anchor": "",
    }
    doc = create_html_document(
        "# hi", title="t", css="", can_back=True, can_forward=True, anchor="</script>"
    )
    assert _nav(doc) == {"back": True, "forward": True, "anchor": "</script>"}
    assert '"</script>' not in doc
