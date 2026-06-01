"""Render a presentation artifact (or any artifact) to PowerPoint (.pptx)."""

from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation as PPTX
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from ..models import Artifact, Presentation, Slide
from ._markdown_blocks import strip_inline

_ACCENT = RGBColor(0x1F, 0x3B, 0x73)


def _artifact_to_presentation(artifact: Artifact) -> Presentation:
    if artifact.presentation:
        return artifact.presentation
    # Derive a deck from a document artifact: one slide per top-level section.
    pres = Presentation(title=artifact.title, subtitle=artifact.subtitle)
    for s in artifact.sections:
        bullets = []
        for line in s.body.splitlines():
            line = line.strip()
            if line.startswith(("-", "*")):
                bullets.append(strip_inline(line.lstrip("-* ")))
        if not bullets:
            sentences = re.split(r"(?<=[.!?])\s+", re.sub(r"[#*|>]", "", s.body))
            bullets = [strip_inline(x.strip()) for x in sentences if 20 < len(x.strip()) < 160][:5]
        pres.slides.append(Slide(title=s.title, bullets=bullets[:6]))
    return pres


def to_pptx(artifact: Artifact, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pres = _artifact_to_presentation(artifact)
    prs = PPTX()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Title slide
    title_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_layout)
    slide.shapes.title.text = pres.title
    if slide.placeholders and len(slide.placeholders) > 1:
        slide.placeholders[1].text = pres.subtitle or ""
    try:
        slide.shapes.title.text_frame.paragraphs[0].runs[0].font.color.rgb = _ACCENT
    except (IndexError, AttributeError):
        pass

    content_layout = prs.slide_layouts[1]
    for s in pres.slides:
        sl = prs.slides.add_slide(content_layout)
        sl.shapes.title.text = s.title
        try:
            sl.shapes.title.text_frame.paragraphs[0].runs[0].font.color.rgb = _ACCENT
        except (IndexError, AttributeError):
            pass
        body = sl.placeholders[1].text_frame
        body.clear()
        for i, b in enumerate(s.bullets or ["—"]):
            para = body.paragraphs[0] if i == 0 else body.add_paragraph()
            para.text = strip_inline(b)
            para.level = 0
            para.font.size = Pt(16)
        if s.speaker_notes:
            sl.notes_slide.notes_text_frame.text = s.speaker_notes

    prs.save(str(path))
    return path
