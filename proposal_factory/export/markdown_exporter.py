"""Render an artifact to Markdown."""

from __future__ import annotations

from ..models import Artifact, Section


def _render_section(s: Section, base_level: int = 2) -> str:
    parts: list[str] = []
    hashes = "#" * min(6, base_level)
    body = s.body.strip()
    # If body already starts with a heading we keep it, else add the title.
    if not body.startswith("#"):
        parts.append(f"{hashes} {s.title}\n")
    parts.append(body)
    for d in s.diagrams:
        parts.append(f"\n\n_Diagram: {d.title} ({d.fmt.value})_\n\n```{_fence(d.fmt.value)}\n{d.content}\n```")
    for sub in s.subsections:
        parts.append("\n\n" + _render_section(sub, base_level + 1))
    return "\n".join(parts)


def _fence(fmt: str) -> str:
    return {"mermaid": "mermaid", "plantuml": "plantuml"}.get(fmt, "")


def to_markdown(artifact: Artifact) -> str:
    lines = [f"# {artifact.title}", ""]
    if artifact.subtitle:
        lines.append(f"*{artifact.subtitle}*\n")
    meta = [
        f"**Type:** {artifact.type.value}",
        f"**Domain:** {artifact.domain.value}",
        f"**Estimated pages:** {artifact.page_estimate()}",
        f"**Words:** {artifact.word_count():,}",
    ]
    lines.append(" · ".join(meta) + "\n")
    if artifact.summary:
        lines.append(f"> {artifact.summary}\n")
    if artifact.review:
        lines.append(f"_Review: {artifact.review.summary()}_\n")

    if artifact.presentation:
        for i, slide in enumerate(artifact.presentation.slides, 1):
            lines.append(f"## Slide {i}: {slide.title}\n")
            for b in slide.bullets:
                lines.append(f"- {b}")
            if slide.diagram:
                lines.append(f"\n```{_fence(slide.diagram.fmt.value)}\n{slide.diagram.content}\n```")
            if slide.speaker_notes:
                lines.append(f"\n> Speaker notes: {slide.speaker_notes}")
            lines.append("")
        return "\n".join(lines)

    for s in artifact.sections:
        lines.append(_render_section(s, base_level=2))
        lines.append("")
    return "\n".join(lines)
