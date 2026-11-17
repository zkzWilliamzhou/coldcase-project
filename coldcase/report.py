"""Standalone offline HTML report. No JavaScript, no external resources.

Every transcript-derived value passes through html.escape before it reaches the
document. Nothing is placed inside a script, URL, or style context.
"""
from __future__ import annotations

import html
from typing import Any

from . import __version__


def _esc(value: object) -> str:
    """Escape text for a text node or quoted attribute. Also encode '=' so a
    pasted attribute-looking payload cannot survive verbatim in the document."""
    return html.escape(str(value), quote=True).replace("=", "&#61;")


_STYLE = """
body{font:14px/1.5 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;
margin:2rem auto;max-width:1100px;padding:0 1rem;color:#1b1f24;background:#fff}
h1{font-size:1.5rem}h2{font-size:1.1rem;margin-top:2rem}
table{border-collapse:collapse;width:100%}th,td{border:1px solid #d0d7de;
padding:.4rem .55rem;text-align:left;vertical-align:top;word-break:break-word}
th{background:#f6f8fa}code{background:#f6f8fa;padding:.1rem .25rem}
.note{background:#fff8c5;border:1px solid #d4a72c;padding:.75rem 1rem}
.ai{color:#8250df}.human{color:#0969da}.unknown{color:#57606a}.mixed{color:#bf3989}
"""


def render_html(attributions: list[dict[str, Any]], meta: dict[str, Any]) -> str:
    counts: dict[str, int] = {}
    for item in attributions:
        verdict = str(item.get("verdict", "unknown"))
        counts[verdict] = counts.get(verdict, 0) + 1
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>coldcase evidence report</title>",
        "<style>" + _STYLE + "</style></head><body>",
        "<h1>coldcase evidence report</h1>",
        "<p>Generated offline by coldcase/%s. No network requests." % _esc(__version__),
        "</p>",
        '<div class="note"><strong>Read this first.</strong> coldcase matches lines to',
        " transcript content. It does not prove an AI wrote a line, does not establish",
        " authorship or copyright, and does not detect AI-generated code.",
        " <code>unknown</code> means no usable transcript evidence was found;",
        " it does not mean a human wrote the line. Synthetic fixtures are labeled",
        " and are not accuracy evidence.</div>",
        "<h2>Counts</h2><ul>",
    ]
    for key in sorted(counts):
        parts.append("<li>%s: %d</li>" % (_esc(key), counts[key]))
    parts += [
        "</ul><h2>Scan metadata</h2><pre>",
        _esc(sorted(meta.items())),
        "</pre><h2>Attributions</h2>",
        "<table><thead><tr><th>file:line</th><th>verdict</th><th>confidence</th>",
        "<th>session</th><th>agent</th><th>evidence</th></tr></thead><tbody>",
    ]
    for item in attributions:
        verdict = str(item.get("verdict", "unknown"))
        evidence = ", ".join(str(v) for v in item.get("evidence", []))
        cells = (
            "%s:%s" % (item.get("path", ""), item.get("line_no", "")),
            verdict,
            str(item.get("confidence", "")),
            str(item.get("session_id", "")),
            str(item.get("agent", "")),
            evidence,
        )
        parts.append("<tr>" + "".join(
            "<td class=\"%s\">%s</td>" % (_esc(verdict), _esc(cell))
            for cell in cells
        ) + "</tr>")
    parts += [
        "</tbody></table>",
        "<h2>Limits</h2><ul>",
        "<li>Only transcript formats listed in the documentation are read.</li>",
        "<li>Rebased, squashed, or moved lines may not match.</li>",
        "<li>The local hash chain is not externally anchored.</li>",
        "</ul></body></html>",
    ]
    return "\n".join(parts) + "\n"
