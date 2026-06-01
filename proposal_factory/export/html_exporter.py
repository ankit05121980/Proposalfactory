"""Render an artifact to a self-contained HTML document."""

from __future__ import annotations

import markdown as md

from ..models import Artifact
from .markdown_exporter import to_markdown

_CSS = """
:root{--accent:#1f3b73;--muted:#5b6577;}
*{box-sizing:border-box;}
body{font-family:'Segoe UI',Helvetica,Arial,sans-serif;color:#1a1f29;line-height:1.6;
max-width:900px;margin:0 auto;padding:48px 32px;background:#fff;}
h1{color:var(--accent);font-size:2.1rem;border-bottom:3px solid var(--accent);padding-bottom:.3em;}
h2{color:var(--accent);margin-top:1.8em;border-left:4px solid var(--accent);padding-left:.5em;}
h3{color:#2a4a85;}
blockquote{border-left:4px solid #c9d6ef;background:#f4f7fd;margin:1em 0;padding:.6em 1em;color:var(--muted);}
table{border-collapse:collapse;width:100%;margin:1em 0;font-size:.95rem;}
th,td{border:1px solid #d7dce5;padding:8px 10px;text-align:left;}
th{background:var(--accent);color:#fff;}
tr:nth-child(even){background:#f6f8fc;}
code,pre{font-family:'JetBrains Mono',Consolas,monospace;}
pre{background:#0f1b33;color:#e8eefc;padding:16px;border-radius:8px;overflow:auto;font-size:.85rem;}
.meta{color:var(--muted);font-size:.9rem;}
.badge{display:inline-block;background:#eef2fb;color:var(--accent);border-radius:12px;
padding:2px 10px;margin-right:6px;font-size:.8rem;}
"""

_MERMAID = (
    '<script type="module">import mermaid from '
    '"https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";'
    "mermaid.initialize({startOnLoad:true});</script>"
)


def to_html(artifact: Artifact, standalone: bool = True) -> str:
    body_md = to_markdown(artifact)
    html_body = md.markdown(
        body_md, extensions=["tables", "fenced_code", "toc", "sane_lists"]
    )
    # Convert mermaid code fences into <pre class="mermaid"> for live rendering.
    html_body = html_body.replace('<code class="language-mermaid">', '<pre class="mermaid">').replace(
        "</code></pre>", "</pre>"
    )
    if not standalone:
        return html_body
    badges = "".join(f'<span class="badge">{t}</span>' for t in artifact.tags)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{artifact.title}</title>
<style>{_CSS}</style>{_MERMAID}
</head><body>
<div class="meta">{badges}</div>
{html_body}
</body></html>"""
