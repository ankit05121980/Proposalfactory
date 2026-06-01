"""Render an artifact to a Microsoft Word (.docx) document."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

from ..models import Artifact
from ._markdown_blocks import parse_blocks, strip_inline
from .markdown_exporter import to_markdown

_ACCENT = RGBColor(0x1F, 0x3B, 0x73)
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")


def _add_rich(paragraph, text: str) -> None:
    """Add text with **bold** runs preserved."""

    pos = 0
    for m in _BOLD_RE.finditer(text):
        if m.start() > pos:
            paragraph.add_run(strip_inline(text[pos : m.start()]))
        run = paragraph.add_run(next(g for g in m.groups() if g is not None))
        run.bold = True
        pos = m.end()
    if pos < len(text):
        paragraph.add_run(strip_inline(text[pos:]))


def _render_blocks(doc: Document, blocks) -> None:
    for kind, payload in blocks:
        if kind == "h":
            level, txt = payload
            h = doc.add_heading(level=min(4, max(1, level)))
            run = h.add_run(strip_inline(txt))
            run.font.color.rgb = _ACCENT
        elif kind == "p":
            p = doc.add_paragraph()
            _add_rich(p, payload)
        elif kind == "bullet":
            p = doc.add_paragraph(style="List Bullet")
            _add_rich(p, payload)
        elif kind == "ordered":
            p = doc.add_paragraph(style="List Number")
            _add_rich(p, payload)
        elif kind == "quote":
            p = doc.add_paragraph()
            p.style = doc.styles["Intense Quote"] if "Intense Quote" in [s.name for s in doc.styles] else p.style
            _add_rich(p, payload)
        elif kind == "code":
            _lang, code = payload
            p = doc.add_paragraph()
            run = p.add_run(code)
            run.font.name = "Consolas"
            run.font.size = Pt(8)
        elif kind == "table":
            header, rows = payload
            table = doc.add_table(rows=1, cols=len(header))
            table.style = "Light Grid Accent 1"
            for j, cell in enumerate(header):
                table.rows[0].cells[j].paragraphs[0].add_run(strip_inline(cell)).bold = True
            for row in rows:
                cells = table.add_row().cells
                for j in range(min(len(cells), len(row))):
                    cells[j].text = strip_inline(row[j])


def to_docx(artifact: Artifact, path: str | Path) -> Path:
    path = Path(path)
    doc = Document()

    # Title page
    title = doc.add_heading(level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(artifact.title)
    run.font.color.rgb = _ACCENT
    if artifact.subtitle:
        sub = doc.add_paragraph(artifact.subtitle)
        sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta = doc.add_paragraph(
        f"{artifact.type.value}  ·  {artifact.domain.value}  ·  ~{artifact.page_estimate()} pages"
    )
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if artifact.summary:
        doc.add_paragraph()
        q = doc.add_paragraph(artifact.summary)
        q.italic = True
    doc.add_page_break()

    if artifact.presentation:
        for i, slide in enumerate(artifact.presentation.slides, 1):
            doc.add_heading(f"Slide {i}: {slide.title}", level=1)
            for b in slide.bullets:
                doc.add_paragraph(strip_inline(b), style="List Bullet")
            if slide.speaker_notes:
                p = doc.add_paragraph()
                p.add_run("Speaker notes: ").bold = True
                p.add_run(slide.speaker_notes)
    else:
        md = to_markdown(artifact)
        # Drop the leading H1/meta already on the title page.
        blocks = parse_blocks(md)
        # skip until first H2 to avoid duplicating the title block
        start = 0
        for idx, (kind, payload) in enumerate(blocks):
            if kind == "h" and payload[0] >= 2:
                start = idx
                break
        _render_blocks(doc, blocks[start:])

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    return path
