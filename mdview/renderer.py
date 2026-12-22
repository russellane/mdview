"""Markdown to HTML rendering with GitHub-style CSS."""

import base64
import html
import json
import mimetypes
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

import markdown

# -------------------------------------------------------------------------------

GITHUB_CSS_LIGHT = """
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans",
        Helvetica, Arial, sans-serif;
    font-size: 16px;
    line-height: 1.5;
    word-wrap: break-word;
    max-width: 980px;
    margin: 0 auto;
    padding: 45px;
    color: #1f2328;
    background-color: #ffffff;
}

a {
    color: #0969da;
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}

h1, h2, h3, h4, h5, h6 {
    margin-top: 24px;
    margin-bottom: 16px;
    font-weight: 600;
    line-height: 1.25;
}

h1 {
    font-size: 2em;
    padding-bottom: 0.3em;
    border-bottom: 1px solid #d1d9e0;
}

h2 {
    font-size: 1.5em;
    padding-bottom: 0.3em;
    border-bottom: 1px solid #d1d9e0;
}

h3 { font-size: 1.25em; }
h4 { font-size: 1em; }
h5 { font-size: 0.875em; }
h6 { font-size: 0.85em; color: #656d76; }

p, blockquote, ul, ol, dl, table, pre {
    margin-top: 0;
    margin-bottom: 16px;
}

blockquote {
    padding: 0 1em;
    color: #656d76;
    border-left: 0.25em solid #d1d9e0;
}

ul, ol {
    padding-left: 2em;
}

li + li {
    margin-top: 0.25em;
}

code {
    padding: 0.2em 0.4em;
    margin: 0;
    font-size: 85%;
    white-space: break-spaces;
    background-color: #eff1f3;
    border-radius: 6px;
    font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas,
        "Liberation Mono", monospace;
}

pre {
    padding: 16px;
    overflow: auto;
    font-size: 85%;
    line-height: 1.45;
    color: #1f2328;
    background-color: #f6f8fa;
    border-radius: 6px;
}

pre code {
    padding: 0;
    margin: 0;
    font-size: 100%;
    background-color: transparent;
    border: 0;
    display: inline;
    line-height: inherit;
    word-wrap: normal;
    white-space: pre;
}

table {
    border-spacing: 0;
    border-collapse: collapse;
    width: max-content;
    max-width: 100%;
    overflow: auto;
}

table th, table td {
    padding: 6px 13px;
    border: 1px solid #d1d9e0;
}

table th {
    font-weight: 600;
    background-color: #f6f8fa;
}

table tr {
    background-color: #ffffff;
    border-top: 1px solid #d1d9e0;
}

table tr:nth-child(2n) {
    background-color: #f6f8fa;
}

img {
    max-width: 100%;
    box-sizing: border-box;
}

hr {
    height: 0.25em;
    padding: 0;
    margin: 24px 0;
    background-color: #d1d9e0;
    border: 0;
}

.task-list-item {
    list-style-type: none;
}

.task-list-item input {
    margin: 0 0.2em 0.25em -1.4em;
    vertical-align: middle;
}

/* Syntax highlighting (Pygments friendly) */
.codehilite { background: #f6f8fa; padding: 16px; border-radius: 6px; overflow: auto; }
.codehilite .hll { background-color: #ffffcc }
.codehilite .c { color: #6a737d } /* Comment */
.codehilite .k { color: #d73a49 } /* Keyword */
.codehilite .o { color: #d73a49 } /* Operator */
.codehilite .cm { color: #6a737d } /* Comment.Multiline */
.codehilite .cp { color: #d73a49 } /* Comment.Preproc */
.codehilite .c1 { color: #6a737d } /* Comment.Single */
.codehilite .cs { color: #6a737d } /* Comment.Special */
.codehilite .gd { color: #b31d28; background-color: #ffeef0 } /* Generic.Deleted */
.codehilite .gi { color: #22863a; background-color: #f0fff4 } /* Generic.Inserted */
.codehilite .gs { font-weight: bold } /* Generic.Strong */
.codehilite .gu { color: #6f42c1; font-weight: bold } /* Generic.Subheading */
.codehilite .kc { color: #005cc5 } /* Keyword.Constant */
.codehilite .kd { color: #d73a49 } /* Keyword.Declaration */
.codehilite .kn { color: #d73a49 } /* Keyword.Namespace */
.codehilite .kp { color: #d73a49 } /* Keyword.Pseudo */
.codehilite .kr { color: #d73a49 } /* Keyword.Reserved */
.codehilite .kt { color: #d73a49 } /* Keyword.Type */
.codehilite .m { color: #005cc5 } /* Literal.Number */
.codehilite .s { color: #032f62 } /* Literal.String */
.codehilite .na { color: #005cc5 } /* Name.Attribute */
.codehilite .nb { color: #005cc5 } /* Name.Builtin */
.codehilite .nc { color: #6f42c1 } /* Name.Class */
.codehilite .no { color: #005cc5 } /* Name.Constant */
.codehilite .nd { color: #6f42c1 } /* Name.Decorator */
.codehilite .ni { color: #24292e } /* Name.Entity */
.codehilite .nf { color: #6f42c1 } /* Name.Function */
.codehilite .nl { color: #005cc5 } /* Name.Label */
.codehilite .nn { color: #6f42c1 } /* Name.Namespace */
.codehilite .nt { color: #22863a } /* Name.Tag */
.codehilite .nv { color: #e36209 } /* Name.Variable */
.codehilite .ow { color: #d73a49 } /* Operator.Word */
.codehilite .w { color: #bbbbbb } /* Text.Whitespace */
.codehilite .mf { color: #005cc5 } /* Literal.Number.Float */
.codehilite .mh { color: #005cc5 } /* Literal.Number.Hex */
.codehilite .mi { color: #005cc5 } /* Literal.Number.Integer */
.codehilite .mo { color: #005cc5 } /* Literal.Number.Oct */
.codehilite .sb { color: #032f62 } /* Literal.String.Backtick */
.codehilite .sc { color: #032f62 } /* Literal.String.Char */
.codehilite .sd { color: #032f62 } /* Literal.String.Doc */
.codehilite .s2 { color: #032f62 } /* Literal.String.Double */
.codehilite .se { color: #032f62 } /* Literal.String.Escape */
.codehilite .sh { color: #032f62 } /* Literal.String.Heredoc */
.codehilite .si { color: #005cc5 } /* Literal.String.Interpol */
.codehilite .sx { color: #032f62 } /* Literal.String.Other */
.codehilite .sr { color: #032f62 } /* Literal.String.Regex */
.codehilite .s1 { color: #032f62 } /* Literal.String.Single */
.codehilite .ss { color: #005cc5 } /* Literal.String.Symbol */
.codehilite .bp { color: #005cc5 } /* Name.Builtin.Pseudo */
.codehilite .vc { color: #e36209 } /* Name.Variable.Class */
.codehilite .vg { color: #e36209 } /* Name.Variable.Global */
.codehilite .vi { color: #e36209 } /* Name.Variable.Instance */
.codehilite .il { color: #005cc5 } /* Literal.Number.Integer.Long */
"""

GITHUB_CSS_DARK = """
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans",
        Helvetica, Arial, sans-serif;
    font-size: 16px;
    line-height: 1.5;
    word-wrap: break-word;
    max-width: 980px;
    margin: 0 auto;
    padding: 45px;
    color: #e6edf3;
    background-color: #0d1117;
}

a {
    color: #58a6ff;
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}

h1, h2, h3, h4, h5, h6 {
    margin-top: 24px;
    margin-bottom: 16px;
    font-weight: 600;
    line-height: 1.25;
}

h1 {
    font-size: 2em;
    padding-bottom: 0.3em;
    border-bottom: 1px solid #30363d;
}

h2 {
    font-size: 1.5em;
    padding-bottom: 0.3em;
    border-bottom: 1px solid #30363d;
}

h3 { font-size: 1.25em; }
h4 { font-size: 1em; }
h5 { font-size: 0.875em; }
h6 { font-size: 0.85em; color: #8b949e; }

p, blockquote, ul, ol, dl, table, pre {
    margin-top: 0;
    margin-bottom: 16px;
}

blockquote {
    padding: 0 1em;
    color: #8b949e;
    border-left: 0.25em solid #30363d;
}

ul, ol {
    padding-left: 2em;
}

li + li {
    margin-top: 0.25em;
}

code {
    padding: 0.2em 0.4em;
    margin: 0;
    font-size: 85%;
    white-space: break-spaces;
    background-color: #343942;
    border-radius: 6px;
    font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas,
        "Liberation Mono", monospace;
}

pre {
    padding: 16px;
    overflow: auto;
    font-size: 85%;
    line-height: 1.45;
    color: #e6edf3;
    background-color: #161b22;
    border-radius: 6px;
}

pre code {
    padding: 0;
    margin: 0;
    font-size: 100%;
    background-color: transparent;
    border: 0;
    display: inline;
    line-height: inherit;
    word-wrap: normal;
    white-space: pre;
}

table {
    border-spacing: 0;
    border-collapse: collapse;
    width: max-content;
    max-width: 100%;
    overflow: auto;
}

table th, table td {
    padding: 6px 13px;
    border: 1px solid #30363d;
}

table th {
    font-weight: 600;
    background-color: #161b22;
}

table tr {
    background-color: #0d1117;
    border-top: 1px solid #30363d;
}

table tr:nth-child(2n) {
    background-color: #161b22;
}

img {
    max-width: 100%;
    box-sizing: border-box;
}

hr {
    height: 0.25em;
    padding: 0;
    margin: 24px 0;
    background-color: #30363d;
    border: 0;
}

.task-list-item {
    list-style-type: none;
}

.task-list-item input {
    margin: 0 0.2em 0.25em -1.4em;
    vertical-align: middle;
}

/* Syntax highlighting (Pygments friendly - dark theme) */
.codehilite { background: #161b22; padding: 16px; border-radius: 6px; overflow: auto; }
.codehilite .hll { background-color: #3b3d41 }
.codehilite .c { color: #8b949e } /* Comment */
.codehilite .k { color: #ff7b72 } /* Keyword */
.codehilite .o { color: #ff7b72 } /* Operator */
.codehilite .cm { color: #8b949e } /* Comment.Multiline */
.codehilite .cp { color: #ff7b72 } /* Comment.Preproc */
.codehilite .c1 { color: #8b949e } /* Comment.Single */
.codehilite .cs { color: #8b949e } /* Comment.Special */
.codehilite .gd { color: #ffa198; background-color: #490202 } /* Generic.Deleted */
.codehilite .gi { color: #56d364; background-color: #0f5323 } /* Generic.Inserted */
.codehilite .gs { font-weight: bold } /* Generic.Strong */
.codehilite .gu { color: #d2a8ff; font-weight: bold } /* Generic.Subheading */
.codehilite .kc { color: #79c0ff } /* Keyword.Constant */
.codehilite .kd { color: #ff7b72 } /* Keyword.Declaration */
.codehilite .kn { color: #ff7b72 } /* Keyword.Namespace */
.codehilite .kp { color: #ff7b72 } /* Keyword.Pseudo */
.codehilite .kr { color: #ff7b72 } /* Keyword.Reserved */
.codehilite .kt { color: #ff7b72 } /* Keyword.Type */
.codehilite .m { color: #79c0ff } /* Literal.Number */
.codehilite .s { color: #a5d6ff } /* Literal.String */
.codehilite .na { color: #79c0ff } /* Name.Attribute */
.codehilite .nb { color: #79c0ff } /* Name.Builtin */
.codehilite .nc { color: #d2a8ff } /* Name.Class */
.codehilite .no { color: #79c0ff } /* Name.Constant */
.codehilite .nd { color: #d2a8ff } /* Name.Decorator */
.codehilite .ni { color: #e6edf3 } /* Name.Entity */
.codehilite .nf { color: #d2a8ff } /* Name.Function */
.codehilite .nl { color: #79c0ff } /* Name.Label */
.codehilite .nn { color: #d2a8ff } /* Name.Namespace */
.codehilite .nt { color: #7ee787 } /* Name.Tag */
.codehilite .nv { color: #ffa657 } /* Name.Variable */
.codehilite .ow { color: #ff7b72 } /* Operator.Word */
.codehilite .w { color: #6e7681 } /* Text.Whitespace */
.codehilite .mf { color: #79c0ff } /* Literal.Number.Float */
.codehilite .mh { color: #79c0ff } /* Literal.Number.Hex */
.codehilite .mi { color: #79c0ff } /* Literal.Number.Integer */
.codehilite .mo { color: #79c0ff } /* Literal.Number.Oct */
.codehilite .sb { color: #a5d6ff } /* Literal.String.Backtick */
.codehilite .sc { color: #a5d6ff } /* Literal.String.Char */
.codehilite .sd { color: #a5d6ff } /* Literal.String.Doc */
.codehilite .s2 { color: #a5d6ff } /* Literal.String.Double */
.codehilite .se { color: #a5d6ff } /* Literal.String.Escape */
.codehilite .sh { color: #a5d6ff } /* Literal.String.Heredoc */
.codehilite .si { color: #79c0ff } /* Literal.String.Interpol */
.codehilite .sx { color: #a5d6ff } /* Literal.String.Other */
.codehilite .sr { color: #a5d6ff } /* Literal.String.Regex */
.codehilite .s1 { color: #a5d6ff } /* Literal.String.Single */
.codehilite .ss { color: #79c0ff } /* Literal.String.Symbol */
.codehilite .bp { color: #79c0ff } /* Name.Builtin.Pseudo */
.codehilite .vc { color: #ffa657 } /* Name.Variable.Class */
.codehilite .vg { color: #ffa657 } /* Name.Variable.Global */
.codehilite .vi { color: #ffa657 } /* Name.Variable.Instance */
.codehilite .il { color: #79c0ff } /* Literal.Number.Integer.Long */
"""

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style media="screen">{css}</style>
    <style media="print">{print_css}</style>
    <style>* {{ -webkit-user-select: text; user-select: text; }}</style>
</head>
<body>
<div id="mdview-content">
{content}
</div>
{script}
</body>
</html>
"""

# Reload on cmd-R, F5, or right-click "Refresh"; calls back into python via pywebview js_api.
RELOAD_SCRIPT = """<style>
#mdview-menu {
    position: fixed; z-index: 1000; display: none; min-width: 120px; padding: 4px 0;
    background: #2d333b; color: #e6edf3; border: 1px solid #444c56; border-radius: 6px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4); font: 13px -apple-system, sans-serif;
    -webkit-user-select: none; user-select: none;
}
#mdview-menu div { padding: 4px 16px; cursor: default; }
#mdview-menu div:hover { background: #316dca; color: #ffffff; }
</style>
<div id="mdview-menu">
    <div id="mdview-back-item">Back</div>
    <div id="mdview-forward-item">Forward</div>
    <div id="mdview-refresh">Refresh</div>
    <div id="mdview-find-item">Find…</div>
    <div id="mdview-source-item">View Source</div>
    <div id="mdview-print-item">Print…</div>
</div>
<script>
(function () {
    var menu = document.getElementById("mdview-menu");
    window.scrollTo(0, __SCROLL_Y__);
    function reload() {
        menu.style.display = "none";
        if (window.pywebview && window.pywebview.api) {
            window.pywebview.api.reload(Math.round(window.scrollY)).then(function (html) {
                document.open();
                document.write(html);
                document.close();
            });
        }
    }
    document.addEventListener("keydown", function (e) {
        if (e.key === "F5" || ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "r")) {
            e.preventDefault();
            reload();
        } else if (e.key === "Escape") {
            menu.style.display = "none";
        }
    });
    document.addEventListener("contextmenu", function (e) {
        e.preventDefault();
        menu.style.display = "block";
        var x = Math.min(e.clientX, window.innerWidth - menu.offsetWidth - 4);
        var y = Math.min(e.clientY, window.innerHeight - menu.offsetHeight - 4);
        menu.style.left = Math.max(0, x) + "px";
        menu.style.top = Math.max(0, y) + "px";
    });
    document.addEventListener("click", function () { menu.style.display = "none"; });
    document.getElementById("mdview-refresh").addEventListener("click", reload);
})();
</script>"""

# View source: cmd-U (or right-click "View Source") toggles between the rendered page and
# the raw Markdown. The mode survives reloads; it runs before RELOAD_SCRIPT so that the
# restored scroll position applies to the restored view.
SOURCE_SCRIPT = """<style>
#mdview-source { white-space: pre-wrap; word-wrap: break-word; }
</style>
<pre id="mdview-source" style="display: none">__SOURCE__</pre>
<script>
(function () {
    var content = document.getElementById("mdview-content");
    var source = document.getElementById("mdview-source");
    var showing = false;
    try { showing = window.sessionStorage.getItem("mdview-source") === "1"; } catch (e) {}

    function apply() {
        content.style.display = showing ? "none" : "";
        source.style.display = showing ? "" : "none";
    }

    function toggle() {
        var menu = document.getElementById("mdview-menu");
        if (menu) { menu.style.display = "none"; }
        var close = document.getElementById("mdview-find-close");
        if (close) { close.click(); }
        showing = !showing;
        try { window.sessionStorage.setItem("mdview-source", showing ? "1" : "0"); } catch (e) {}
        apply();
        window.scrollTo(0, 0);
        // Charts drawn while hidden had no width to measure; redraw them.
        if (!showing) { window.dispatchEvent(new Event("resize")); }
    }

    apply();
    document.addEventListener("keydown", function (e) {
        if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "u") {
            e.preventDefault();
            toggle();
        }
    });
    document.addEventListener("contextmenu", function () {
        var item = document.getElementById("mdview-source-item");
        if (item) { item.textContent = showing ? "View Rendered" : "View Source"; }
    });
    document.addEventListener("click", function (e) {
        if (e.target && e.target.id === "mdview-source-item") { toggle(); }
    });
})();
</script>"""

# Find in page: cmd-F/ctrl-F (or right-click "Find…") opens the find bar; Enter/cmd-G next,
# shift-Enter/shift-cmd-G previous, Escape closes. Case-insensitive unless
# "Aa" is toggled on (state survives reloads); highlights all matches.
SEARCH_SCRIPT = """<style>
#mdview-find {
    position: fixed; top: 8px; right: 16px; z-index: 1001; display: none;
    align-items: center; gap: 6px; padding: 6px 8px;
    background: #2d333b; color: #e6edf3; border: 1px solid #444c56; border-radius: 6px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4); font: 13px -apple-system, sans-serif;
}
#mdview-find input {
    width: 220px; padding: 3px 6px; font: inherit; color: inherit; background: #22272e;
    border: 1px solid #444c56; border-radius: 4px; outline: none;
}
#mdview-find input:focus { border-color: #316dca; }
#mdview-find span { min-width: 64px; text-align: center; opacity: 0.8;
    -webkit-user-select: none; user-select: none; }
#mdview-find button {
    padding: 2px 7px; font: inherit; color: inherit; background: transparent;
    border: 1px solid transparent; border-radius: 4px; cursor: pointer;
}
#mdview-find button:hover { background: #444c56; }
#mdview-find button.mdview-on { background: #316dca; color: #ffffff; }
mark.mdview-hit { background: #bb800966; color: inherit; border-radius: 2px; }
mark.mdview-hit.mdview-current { background: #f2cc60; color: #1f2328; }
</style>
<div id="mdview-find">
    <input id="mdview-find-input" type="text" placeholder="Find" spellcheck="false">
    <button id="mdview-find-case" title="Match case">Aa</button>
    <span id="mdview-find-count"></span>
    <button id="mdview-find-prev" title="Previous (shift-Enter)">&#x2191;</button>
    <button id="mdview-find-next" title="Next (Enter)">&#x2193;</button>
    <button id="mdview-find-close" title="Close (Escape)">&#x2715;</button>
</div>
<script>
(function () {
    var bar = document.getElementById("mdview-find");
    var input = document.getElementById("mdview-find-input");
    var count = document.getElementById("mdview-find-count");
    var caseBtn = document.getElementById("mdview-find-case");
    var matchCase = false;
    try { matchCase = window.sessionStorage.getItem("mdview-find-case") === "1"; } catch (e) {}
    caseBtn.classList.toggle("mdview-on", matchCase);
    function fold(text) { return matchCase ? text : text.toLowerCase(); }
    var hits = [];
    var current = -1;
    var SKIP = { SCRIPT: 1, STYLE: 1, TEXTAREA: 1, svg: 1, SVG: 1, CANVAS: 1 };
    var OWN = { "mdview-find": 1, "mdview-menu": 1 };

    function clear() {
        hits.forEach(function (mark) {
            var parent = mark.parentNode;
            if (!parent) { return; }
            parent.replaceChild(document.createTextNode(mark.textContent), mark);
            parent.normalize();
        });
        hits = [];
        current = -1;
    }

    function textNodes() {
        var nodes = [];
        var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
            acceptNode: function (node) {
                for (var el = node.parentNode; el && el !== document.body; el = el.parentNode) {
                    if (SKIP[el.nodeName] || OWN[el.id] || el.style.display === "none") {
                        return NodeFilter.FILTER_REJECT;
                    }
                }
                return node.nodeValue ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
            }
        });
        while (walker.nextNode()) { nodes.push(walker.currentNode); }
        return nodes;
    }

    function search() {
        clear();
        var query = fold(input.value);
        if (query) {
            textNodes().forEach(function (node) {
                var lower = fold(node.nodeValue);
                var idx = lower.indexOf(query);
                while (idx !== -1) {
                    var match = node.splitText(idx);
                    node = match.splitText(query.length);
                    var mark = document.createElement("mark");
                    mark.className = "mdview-hit";
                    match.parentNode.replaceChild(mark, match);
                    mark.appendChild(match);
                    hits.push(mark);
                    lower = fold(node.nodeValue);
                    idx = lower.indexOf(query);
                }
            });
        }
        if (hits.length) {
            var y = window.scrollY;
            current = 0;
            for (var i = 0; i < hits.length; i++) {
                if (hits[i].getBoundingClientRect().top + window.scrollY >= y) {
                    current = i;
                    break;
                }
            }
            show();
        } else {
            count.textContent = query ? "0 of 0" : "";
        }
    }

    function show() {
        hits.forEach(function (mark, i) {
            mark.classList.toggle("mdview-current", i === current);
        });
        count.textContent = (current + 1) + " of " + hits.length;
        hits[current].scrollIntoView({ block: "center" });
    }

    function step(delta) {
        if (!hits.length) { return; }
        current = (current + delta + hits.length) % hits.length;
        show();
    }

    function open() {
        document.getElementById("mdview-menu").style.display = "none";
        bar.style.display = "flex";
        var sel = window.getSelection().toString();
        if (sel && sel.indexOf("\\n") === -1) { input.value = sel; search(); }
        input.focus();
        input.select();
    }

    function close() {
        clear();
        count.textContent = "";
        bar.style.display = "none";
    }

    input.addEventListener("input", search);
    input.addEventListener("keydown", function (e) {
        if (e.key === "Enter") { e.preventDefault(); step(e.shiftKey ? -1 : 1); }
    });
    document.addEventListener("keydown", function (e) {
        var mod = e.metaKey || e.ctrlKey;
        var key = e.key.toLowerCase();
        if (mod && key === "f") {
            e.preventDefault();
            open();
        } else if (mod && key === "g") {
            e.preventDefault();
            if (bar.style.display !== "flex") { open(); } else { step(e.shiftKey ? -1 : 1); }
        } else if (e.key === "Escape" && bar.style.display === "flex") {
            close();
        }
    });
    function on(id, fn) { document.getElementById(id).addEventListener("click", fn); }
    on("mdview-find-item", open);
    on("mdview-find-prev", function () { step(-1); });
    on("mdview-find-next", function () { step(1); });
    on("mdview-find-close", close);
    on("mdview-find-case", function () {
        matchCase = !matchCase;
        try { window.sessionStorage.setItem("mdview-find-case", matchCase ? "1" : "0"); }
        catch (e) {}
        caseBtn.classList.toggle("mdview-on", matchCase);
        search();
        input.focus();
    });
})();
</script>"""

# Print: cmd-P (or right-click "Print…") opens the print panel for whichever view is showing
# (rendered or source). Paper always gets the light theme (HTML_TEMPLATE's print stylesheet):
# WebKit drops backgrounds when printing, so dark-theme text would print light-on-white.
# Charts bake their text color in at draw time, so override it here.
PRINT_SCRIPT = """<style>
@media print {
    body { padding: 0; }
    #mdview-menu, #mdview-find, #mdview-nav { display: none !important; }
    .mdview-chart text { fill: #1f2328; }
    h1, h2, h3, h4, h5, h6 { page-break-after: avoid; }
    img, tr, .mdview-chart { page-break-inside: avoid; }
}
</style>
<script>
(function () {
    function printPage() {
        document.getElementById("mdview-menu").style.display = "none";
        window.print();
    }
    document.addEventListener("keydown", function (e) {
        if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "p") {
            e.preventDefault();
            printPage();
        }
    });
    document.getElementById("mdview-print-item").addEventListener("click", printPage);
})();
</script>"""

# Back and forward: the buttons at top left, cmd-[ and cmd-] (or cmd-left and cmd-right), or
# right-click "Back" and "Forward". A link to "#anchor" jumps within the page and a link to a
# Markdown file opens it in this window, each a step that back undoes; other links open
# outside mdview. Python keeps the history (MdviewCLI.follow), as the document is replaced
# when another file opens; __NAV__ says whether back and forward can go, and the anchor to
# show on arrival. It runs last, so the anchor's place is measured after charts are drawn.
NAV_SCRIPT = """<style>
#mdview-nav {
    position: fixed; top: 8px; left: 8px; z-index: 1001; display: flex; gap: 4px;
    -webkit-user-select: none; user-select: none;
}
#mdview-nav button {
    width: 28px; height: 24px; padding: 0 0 2px; font: 17px -apple-system, sans-serif;
    color: #e6edf3; background: #2d333b; border: 1px solid #444c56; border-radius: 6px;
    cursor: pointer;
}
#mdview-nav button:hover:enabled { background: #316dca; color: #ffffff; }
#mdview-nav button:disabled { opacity: 0.35; cursor: default; }
#mdview-menu div.mdview-disabled { opacity: 0.4; }
#mdview-menu div.mdview-disabled:hover { background: none; color: inherit; }
</style>
<div id="mdview-nav">
    <button id="mdview-back" title="Back (&#x2318;[)">&#x2039;</button>
    <button id="mdview-forward" title="Forward (&#x2318;])">&#x203A;</button>
</div>
<script>
(function () {
    var nav = __NAV__;
    var back = document.getElementById("mdview-back");
    var forward = document.getElementById("mdview-forward");
    var backItem = document.getElementById("mdview-back-item");
    var forwardItem = document.getElementById("mdview-forward-item");

    function api() { return window.pywebview && window.pywebview.api; }

    function enable(canBack, canForward) {
        back.disabled = !canBack;
        forward.disabled = !canForward;
        backItem.className = canBack ? "" : "mdview-disabled";
        forwardItem.className = canForward ? "" : "mdview-disabled";
    }

    function target(id) {
        return document.getElementById(id) || document.getElementsByName(id)[0];
    }

    // Python answers with a document to show, or where to scroll in this one.
    function show(r) {
        if (!r) { return; }
        if (r.html) {
            document.open();
            document.write(r.html);
            document.close();
            return;
        }
        var el = r.anchor && target(r.anchor);
        if (el) { el.scrollIntoView(); } else { window.scrollTo(0, r.y); }
        enable(r.back, r.forward);
    }

    function go(button) {
        if (!button.disabled && api()) {
            api()[button === back ? "back" : "forward"](Math.round(window.scrollY)).then(show);
        }
    }

    enable(nav.back, nav.forward);
    if (nav.anchor && target(nav.anchor)) { target(nav.anchor).scrollIntoView(); }

    back.addEventListener("click", function () { go(back); });
    forward.addEventListener("click", function () { go(forward); });
    backItem.addEventListener("click", function () { go(back); });
    forwardItem.addEventListener("click", function () { go(forward); });
    document.addEventListener("keydown", function (e) {
        if (!(e.metaKey || e.ctrlKey) || e.shiftKey || e.altKey) { return; }
        // In the find box, cmd-left and cmd-right move the cursor.
        var typing = e.target && e.target.tagName === "INPUT";
        if (e.key === "[" || (e.key === "ArrowLeft" && !typing)) {
            e.preventDefault();
            go(back);
        } else if (e.key === "]" || (e.key === "ArrowRight" && !typing)) {
            e.preventDefault();
            go(forward);
        }
    });
    document.addEventListener("click", function (e) {
        var link = e.target.closest ? e.target.closest("a[href]") : null;
        if (!link || !api()) { return; }
        // Left to itself, the window would show the link in place of this document.
        e.preventDefault();
        var href = link.getAttribute("href");
        if (href.charAt(0) === "#") {
            var id = href.slice(1);
            try { id = decodeURIComponent(id); } catch (err) {}
            if (!target(id)) { return; }
        }
        api().follow(href, Math.round(window.scrollY)).then(show);
    });
})();
</script>"""

# Click a table header to sort by that column: ascending, descending, then original order.
# Date columns (Saturday, December 19, 2026, 11:18 AM MST / Tue, Feb 3 / 2026-12-19 11:18)
# sort by date; a date without a year sorts within one year.
# Numeric columns ($1,234 / −7.9% / +$13,550.00 (−6.5%)) sort by their leading number.
# Empty cells and a lone dash (–, —, −, -) are blank: they sort last, and don't stop a
# column from sorting by number or date.
# Total rows (first cell starting with "Total", or empty) stay at the bottom.
TABLE_SORT_SCRIPT = """<style>
th[data-mdview-sort] { cursor: pointer; -webkit-user-select: none; user-select: none; }
th[data-mdview-sort]::after { content: "\\00a0\\2195"; opacity: 0.3; }
th[data-mdview-sort="asc"]::after { content: "\\00a0\\25B2"; opacity: 0.8; }
th[data-mdview-sort="desc"]::after { content: "\\00a0\\25BC"; opacity: 0.8; }
</style>
<script>
(function () {
    function num(text) {
        var t = text.replace(/[\\u2212\\u2013]/g, "-").replace(/[$,%+~*\\s]/g, "");
        var m = t.match(/^-?\\d+(\\.\\d+)?/);
        return m ? parseFloat(m[0]) : null;
    }
    function blank(text) {
        return /^[\u2013\u2014\u2212-]?$/.test(text);
    }
    var MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split(" ");
    var ISO_DATE = /^(\\d{4})-(\\d{1,2})-(\\d{1,2})(?:[T ](\\d{1,2}):(\\d{2})(?::(\\d{2}))?)?$/;
    var NAMED_DATE = new RegExp("^(?:(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\\\\.?,? )?" +
        "(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\\\.? (\\\\d{1,2})" +
        "(?:,? (\\\\d{4}))?(?:,? (\\\\d{1,2}):(\\\\d{2}) ?([ap])?\\\\.?m?\\\\.?)?" +
        "(?: [a-z]{2,5})?$", "i");
    function date(text) {
        var t = text.replace(/\\s+/g, " ").trim(), m = t.match(ISO_DATE), h;
        if (m) {
            return Date.UTC(+m[1], m[2] - 1, +m[3], +(m[4] || 0), +(m[5] || 0), +(m[6] || 0));
        }
        m = t.match(NAMED_DATE);
        if (!m) { return null; }
        h = m[4] ? +m[4] % (m[6] ? 12 : 24) + (/p/i.test(m[6] || "") ? 12 : 0) : 0;
        return Date.UTC(m[3] ? +m[3] : 2000, MONTHS.indexOf(m[1].toLowerCase()), +m[2],
            h, m[5] ? +m[5] : 0);
    }
    function isTotal(row) {
        var c = row.cells[0];
        if (!c) { return true; }
        var t = c.textContent.trim();
        return t === "" || /^total\\b/i.test(t);
    }
    function sortTable(table, col, th) {
        var tbody = table.tBodies[0];
        if (!tbody) { return; }
        var state = th.getAttribute("data-mdview-sort");
        var next = state === "none" ? "asc" : state === "asc" ? "desc" : "none";
        table.querySelectorAll("th[data-mdview-sort]").forEach(function (h) {
            h.setAttribute("data-mdview-sort", "none");
        });
        th.setAttribute("data-mdview-sort", next);
        var rows = Array.prototype.slice.call(tbody.rows);
        var body = rows.filter(function (r) { return !isTotal(r); });
        var totals = rows.filter(isTotal);
        function cell(r) { return r.cells[col] ? r.cells[col].textContent.trim() : ""; }
        if (next === "none") {
            body.sort(function (a, b) { return a._mdviewIndex - b._mdviewIndex; });
        } else {
            var filled = body.filter(function (r) { return !blank(cell(r)); });
            var dated = filled.length > 0 && filled.every(function (r) {
                return date(cell(r)) !== null;
            });
            var numeric = body.every(function (r) {
                return blank(cell(r)) || num(cell(r)) !== null;
            });
            var dir = next === "asc" ? 1 : -1;
            body.sort(function (a, b) {
                var x = cell(a), y = cell(b);
                if (blank(x) || blank(y)) { return blank(x) - blank(y); }
                var d = dated ? date(x) - date(y) : numeric ? num(x) - num(y) :
                    x.localeCompare(y, undefined, { numeric: true, sensitivity: "base" });
                return d * dir || a._mdviewIndex - b._mdviewIndex;
            });
        }
        body.concat(totals).forEach(function (r) { tbody.appendChild(r); });
        var detail = { col: col, state: next };
        table.dispatchEvent(new CustomEvent("mdview-sort", { detail: detail }));
    }
    window.mdview = { num: num, isTotal: isTotal };
    document.querySelectorAll("table").forEach(function (table) {
        var tbody = table.tBodies[0];
        if (!table.tHead || !tbody) { return; }
        Array.prototype.forEach.call(tbody.rows, function (r, i) { r._mdviewIndex = i; });
        Array.prototype.forEach.call(table.tHead.rows[0].cells, function (th, col) {
            th.setAttribute("data-mdview-sort", "none");
            th.title = "Click to sort";
            th.addEventListener("click", function () { sortTable(table, col, th); });
        });
    });
})();
</script>"""

# Draw a bar chart from the table above a ```chart block, as inline SVG. The block holds
# "key: value" lines, all optional:
#   - type  hbar | vbar (default hbar)
#   - label column for bar labels (default first column)
#   - value column for bar values (default first numeric column)
#   - title title while showing the `value` column (default its header)
# Sorting the table redraws the chart in the new row order. Sorting by a numeric column
# also switches the chart to that column; restoring the original order restores `value`.
CHART_SCRIPT = """<style>
.mdview-chart { margin: 8px 0 24px; }
.mdview-chart svg { display: block; overflow: visible; }
.mdview-chart-error { color: #f85149; font-size: 13px; }
</style>
<script>
(function () {
    var M = window.mdview;
    if (!M) { return; }
    var SVGNS = "http://www.w3.org/2000/svg";
    var FONT = "13px -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
    var TITLE_FONT = "600 15px -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
    var ctx = document.createElement("canvas").getContext("2d");
    function textWidth(s, font) { ctx.font = font || FONT; return ctx.measureText(s).width; }
    function isDark() {
        var m = getComputedStyle(document.body).backgroundColor.match(/[0-9.]+/g);
        return m ? 0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2] < 128 : false;
    }
    function el(name, attrs, parent, text) {
        var e = document.createElementNS(SVGNS, name);
        Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
        if (text !== undefined) { e.textContent = text; }
        if (parent) { parent.appendChild(e); }
        return e;
    }
    function fit(s, w) {
        if (textWidth(s) <= w) { return s; }
        while (s.length > 1 && textWidth(s + "…") > w) { s = s.slice(0, -1); }
        return s + "…";
    }
    function findTable(div) {
        for (var e = div.previousElementSibling; e; e = e.previousElementSibling) {
            if (e.tagName === "TABLE") { return e; }
            if (/^H[1-6]$/.test(e.tagName)) { return null; }
        }
        return null;
    }
    function headers(table) {
        return Array.prototype.map.call(table.tHead.rows[0].cells, function (c) {
            return c.textContent.trim();
        });
    }
    function cellText(r, c) { return r.cells[c] ? r.cells[c].textContent.trim() : ""; }
    function bodyRows(table) {
        return Array.prototype.filter.call(table.tBodies[0].rows, function (r) {
            return !M.isTotal(r);
        });
    }
    function isNumericCol(table, c) {
        var vals = bodyRows(table).map(function (r) { return cellText(r, c); })
            .filter(function (t) { return t !== ""; });
        return vals.length > 0 && vals.every(function (t) { return M.num(t) !== null; });
    }
    function extent(data) {
        var vs = data.map(function (d) { return d.v; });
        var lo = Math.min(0, Math.min.apply(null, vs));
        var hi = Math.max(0, Math.max.apply(null, vs));
        return hi === lo ? [lo, lo + 1] : [lo, hi];
    }
    function hbar(svgParent, data, title, W, C, ink) {
        var rowH = 26, barH = 16, titleH = 30, pad = 8;
        function widest(key) {
            return Math.max.apply(null, data.map(function (d) { return textWidth(d[key]); }));
        }
        var labelW = widest("label") + 16, valW = widest("text") + 10;
        var ext = extent(data), lo = ext[0], hi = ext[1];
        var x0 = labelW + (lo < 0 ? valW : 0), x1 = W - (hi > 0 ? valW : 0) - pad;
        if (x1 - x0 < 120) { x1 = x0 + 120; W = x1 + valW + pad; }
        function x(v) { return x0 + (v - lo) / (hi - lo) * (x1 - x0); }
        var H = titleH + data.length * rowH + pad, zx = x(0);
        var svg = el("svg", { width: W, height: H, role: "img", "aria-label": title },
            svgParent);
        el("text", { x: 0, y: 16, fill: ink, style: "font:" + TITLE_FONT }, svg, title);
        data.forEach(function (d, i) {
            var cy = titleH + i * rowH + rowH / 2, end = x(d.v);
            var bx = Math.min(zx, end), bw = Math.max(1, Math.abs(end - zx));
            el("text", { x: labelW - 10, y: cy, "text-anchor": "end",
                "dominant-baseline": "central", fill: ink, style: "font:" + FONT },
                svg, d.label);
            var bar = el("rect", { x: bx, y: cy - barH / 2, width: bw, height: barH, rx: 3,
                fill: d.v < 0 ? C.neg : C.pos }, svg);
            el("title", {}, bar, d.label + ": " + d.text);
            el("text", { x: d.v < 0 ? bx - 5 : bx + bw + 5, y: cy,
                "dominant-baseline": "central", "text-anchor": d.v < 0 ? "end" : "start",
                fill: C.ink2, style: "font:" + FONT }, svg, d.text);
        });
        el("line", { x1: zx, x2: zx, y1: titleH - 2, y2: H - pad + 2, stroke: C.axis }, svg);
    }
    function vbar(svgParent, data, title, W, C, ink) {
        var titleH = 30, valH = 18, plotH = 220, labelH = 22, pad = 8;
        var ext = extent(data), lo = ext[0], hi = ext[1];
        var slot = (W - 2 * pad) / data.length, barW = Math.min(44, slot * 0.6);
        var top = titleH + valH, bottom = top + plotH;
        function y(v) { return bottom - (v - lo) / (hi - lo) * plotH; }
        var labelY = bottom + (lo < 0 ? valH : 0) + 14, H = labelY + labelH / 2 + pad, zy = y(0);
        var svg = el("svg", { width: W, height: H, role: "img", "aria-label": title },
            svgParent);
        el("text", { x: 0, y: 16, fill: ink, style: "font:" + TITLE_FONT }, svg, title);
        data.forEach(function (d, i) {
            var cx = pad + slot * (i + 0.5), end = y(d.v);
            var by = Math.min(zy, end), bh = Math.max(1, Math.abs(end - zy));
            var bar = el("rect", { x: cx - barW / 2, y: by, width: barW, height: bh, rx: 3,
                fill: d.v < 0 ? C.neg : C.pos }, svg);
            el("title", {}, bar, d.label + ": " + d.text);
            el("text", { x: cx, y: d.v < 0 ? by + bh + 13 : by - 5, "text-anchor": "middle",
                fill: C.ink2, style: "font:" + FONT }, svg, fit(d.text, slot - 2));
            el("text", { x: cx, y: labelY, "text-anchor": "middle", fill: ink,
                style: "font:" + FONT }, svg, fit(d.label, slot - 4));
        });
        el("line", { x1: pad, x2: W - pad, y1: zy, y2: zy, stroke: C.axis }, svg);
    }
    function render(chart) {
        var table = chart.table, cfg = chart.cfg, data = [];
        bodyRows(table).forEach(function (r) {
            var t = cellText(r, chart.valueCol), v = M.num(t);
            if (v !== null) { data.push({ label: cellText(r, chart.labelCol), text: t, v: v }); }
        });
        var hdr = headers(table)[chart.valueCol];
        var title = chart.valueCol === chart.initialCol && cfg.title ? cfg.title : hdr;
        chart.div.innerHTML = "";
        if (!data.length) { return; }
        var C = isDark()
            ? { pos: "#338ced", neg: "#eb6263", ink2: "#9c9c9c", axis: "#474747" }
            : { pos: "#257de0", neg: "#ec4647", ink2: "#666666", axis: "#c2c2c2" };
        var ink = getComputedStyle(document.body).color;
        var W = Math.max(360, Math.min(chart.div.clientWidth || 800, 900));
        (cfg.type === "vbar" ? vbar : hbar)(chart.div, data, title, W, C, ink);
    }
    function fail(div, msg) {
        div.innerHTML = "";
        var e = document.createElement("div");
        e.className = "mdview-chart-error";
        e.textContent = "chart: " + msg;
        div.appendChild(e);
    }
    var charts = [];
    document.querySelectorAll("div.mdview-chart").forEach(function (div) {
        var cfg = {};
        try {
            cfg = JSON.parse(div.getAttribute("data-config") || "{}");
        } catch (e) {
            cfg = {};
        }
        var table = findTable(div);
        if (!table || !table.tHead || !table.tBodies[0]) {
            return fail(div, "no table found above this block");
        }
        var names = headers(table);
        var labelCol = cfg.label ? names.indexOf(cfg.label) : 0;
        if (labelCol < 0) { return fail(div, "no column named '" + cfg.label + "'"); }
        var valueCol = -1;
        if (cfg.value) {
            valueCol = names.indexOf(cfg.value);
            if (valueCol < 0) { return fail(div, "no column named '" + cfg.value + "'"); }
        } else {
            for (var c = 0; c < names.length && valueCol < 0; c++) {
                if (c !== labelCol && isNumericCol(table, c)) { valueCol = c; }
            }
            if (valueCol < 0) { return fail(div, "no numeric column to chart"); }
        }
        var chart = { div: div, table: table, cfg: cfg, labelCol: labelCol,
            valueCol: valueCol, initialCol: valueCol };
        charts.push(chart);
        table.addEventListener("mdview-sort", function (e) {
            var col = e.detail.col;
            if (e.detail.state === "none") {
                chart.valueCol = chart.initialCol;
            } else if (col !== chart.labelCol && isNumericCol(table, col)) {
                chart.valueCol = col;
            }
            render(chart);
        });
        render(chart);
    });
    var timer;
    window.addEventListener("resize", function () {
        clearTimeout(timer);
        timer = setTimeout(function () { charts.forEach(render); }, 100);
    });
})();
</script>"""

_CHART_BLOCK = re.compile(r"^```chart[ \t]*\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL)


def chart_blocks_to_html(md_content: str) -> str:
    """Replace each ```chart block with a placeholder div that CHART_SCRIPT draws into."""

    def repl(match: re.Match[str]) -> str:
        cfg = {}
        for line in match.group(1).splitlines():
            key, sep, value = line.partition(":")
            if sep and key.strip():
                cfg[key.strip().lower()] = value.strip()
        data = html.escape(json.dumps(cfg), quote=True)
        return f'\n<div class="mdview-chart" data-config="{data}"></div>\n'

    return _CHART_BLOCK.sub(repl, md_content)


_IMG_SRC = re.compile(r'(<img\b[^>]*?\bsrc=")([^"]+)(")', re.IGNORECASE)


def inline_local_images(html: str, base_dir: Path) -> str:
    """Replace relative/local `<img src>` paths with data URIs.

    The document is handed to the window as a string, so it has no base URL and relative
    image paths would not resolve. Remote (http/https/data) sources are left alone, as are
    paths that don't exist.
    """

    def repl(match: re.Match[str]) -> str:
        src = match.group(2)
        url = urlparse(src)
        if url.scheme not in ("", "file"):
            return match.group(0)
        path = Path(unquote(url.path)).expanduser()
        if not path.is_absolute():
            path = base_dir / path
        mime = mimetypes.guess_type(path.name)[0]
        if not mime or not mime.startswith("image/") or not path.is_file():
            return match.group(0)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"{match.group(1)}data:{mime};base64,{data}{match.group(3)}"

    return _IMG_SRC.sub(repl, html)


def render_markdown(md_content: str) -> str:
    """Convert Markdown content to HTML using GitHub-flavored extensions."""

    md = markdown.Markdown(
        extensions=[
            "fenced_code",
            "codehilite",
            "tables",
            "toc",
            "nl2br",
            "sane_lists",
            "smarty",
            "md_in_html",
        ],
        extension_configs={
            "codehilite": {
                "css_class": "codehilite",
                "guess_lang": True,
            },
        },
    )
    return md.convert(chart_blocks_to_html(md_content))


# Past the first three, each argument is optional, with a default, and passed by keyword.
def create_html_document(  # noqa: PLR0913
    md_content: str,
    title: str,
    css: str,
    scroll_y: int = 0,
    base_dir: Path | None = None,
    can_back: bool = False,
    can_forward: bool = False,
    anchor: str = "",
) -> str:
    """Create a complete HTML document with GitHub styling.

    `base_dir` is the directory relative image paths resolve against; local images are
    embedded as data URIs. `can_back` and `can_forward` enable the back and forward
    buttons, and the page opens at `anchor`, if given and found, instead of `scroll_y`.
    """

    html_content = render_markdown(md_content)
    if base_dir is not None:
        html_content = inline_local_images(html_content, base_dir)
    script = SOURCE_SCRIPT.replace("__SOURCE__", html.escape(md_content, quote=False))
    script += RELOAD_SCRIPT.replace("__SCROLL_Y__", str(int(scroll_y)))
    script += SEARCH_SCRIPT + TABLE_SORT_SCRIPT + CHART_SCRIPT + PRINT_SCRIPT
    nav = json.dumps({"back": can_back, "forward": can_forward, "anchor": anchor})
    # "<" escaped, so that no "</script>" in an anchor ends the script early.
    script += NAV_SCRIPT.replace("__NAV__", nav.replace("<", "\\u003c"))
    return HTML_TEMPLATE.format(
        title=title,
        css=css,
        print_css=GITHUB_CSS_LIGHT,
        content=html_content,
        script=script,
    )
