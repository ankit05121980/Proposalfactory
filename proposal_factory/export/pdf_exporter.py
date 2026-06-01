"""Render an artifact to PDF using reportlab."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ..models import Artifact
from ._markdown_blocks import parse_blocks, strip_inline
from .markdown_exporter import to_markdown

_ACCENT = colors.HexColor("#1f3b73")


def _inline_html(text: str) -> str:
    import re

    text = (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"__(.+?)__", r"<b>\1</b>", text)
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
    text = re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", text)
    return text


def to_pdf(artifact: Artifact, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(path), pagesize=LETTER, topMargin=0.8 * inch, bottomMargin=0.8 * inch
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("PFTitle", parent=styles["Title"], textColor=_ACCENT, fontSize=24))
    styles.add(ParagraphStyle("PFSub", parent=styles["Normal"], alignment=TA_CENTER, fontSize=12, textColor=colors.grey))
    for i, sz in ((1, 18), (2, 15), (3, 13), (4, 11)):
        styles.add(
            ParagraphStyle(
                f"PFH{i}", parent=styles["Heading1"], textColor=_ACCENT, fontSize=sz, spaceBefore=12, spaceAfter=6
            )
        )
    body = ParagraphStyle("PFBody", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=6)
    quote = ParagraphStyle("PFQuote", parent=body, leftIndent=12, textColor=colors.HexColor("#5b6577"), fontName="Helvetica-Oblique")
    code = ParagraphStyle("PFCode", parent=body, fontName="Courier", fontSize=7, leading=9, backColor=colors.HexColor("#f2f4f8"))

    flow = [Paragraph(strip_inline(artifact.title), styles["PFTitle"])]
    if artifact.subtitle:
        flow.append(Paragraph(strip_inline(artifact.subtitle), styles["PFSub"]))
    flow.append(Spacer(1, 6))
    flow.append(
        Paragraph(
            f"{artifact.type.value} &middot; {artifact.domain.value} &middot; ~{artifact.page_estimate()} pages",
            styles["PFSub"],
        )
    )
    if artifact.summary:
        flow.append(Spacer(1, 12))
        flow.append(Paragraph(_inline_html(artifact.summary), quote))
    flow.append(PageBreak())

    if artifact.presentation:
        for i, slide in enumerate(artifact.presentation.slides, 1):
            flow.append(Paragraph(f"Slide {i}: {strip_inline(slide.title)}", styles["PFH1"]))
            for b in slide.bullets:
                flow.append(Paragraph("&bull; " + _inline_html(b), body))
            if slide.speaker_notes:
                flow.append(Paragraph("<i>Notes: " + _inline_html(slide.speaker_notes) + "</i>", quote))
            flow.append(Spacer(1, 8))
    else:
        blocks = parse_blocks(to_markdown(artifact))
        start = 0
        for idx, (kind, payload) in enumerate(blocks):
            if kind == "h" and payload[0] >= 2:
                start = idx
                break
        for kind, payload in blocks[start:]:
            if kind == "h":
                lvl, txt = payload
                flow.append(Paragraph(strip_inline(txt), styles[f"PFH{min(4,lvl)}"]))
            elif kind == "p":
                flow.append(Paragraph(_inline_html(payload), body))
            elif kind in ("bullet", "ordered"):
                marker = "&bull; " if kind == "bullet" else ""
                flow.append(Paragraph(marker + _inline_html(payload), body))
            elif kind == "quote":
                flow.append(Paragraph(_inline_html(payload), quote))
            elif kind == "code":
                _lang, c = payload
                for line in c.splitlines() or [""]:
                    flow.append(Paragraph(strip_inline(line).replace(" ", "&nbsp;") or "&nbsp;", code))
            elif kind == "table":
                header, rows = payload
                data = [[Paragraph(_inline_html(c), body) for c in header]]
                for r in rows:
                    data.append([Paragraph(_inline_html(c), body) for c in r])
                t = Table(data, repeatRows=1, hAlign="LEFT")
                t.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), _ACCENT),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c7cfdb")),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6f8fc")]),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ]
                    )
                )
                flow.append(t)
                flow.append(Spacer(1, 8))

    doc.build(flow)
    return path
