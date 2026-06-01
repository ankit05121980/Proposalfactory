"""Unified export facade."""

from __future__ import annotations

from pathlib import Path

from ..models import Artifact
from .docx_exporter import to_docx
from .html_exporter import to_html
from .markdown_exporter import to_markdown
from .pdf_exporter import to_pdf
from .pptx_exporter import to_pptx

EXPORT_FORMATS = ["md", "html", "docx", "pdf", "pptx"]


def _safe_name(artifact: Artifact) -> str:
    base = "".join(c if c.isalnum() else "_" for c in artifact.title).strip("_").lower()
    return f"{base[:60] or 'artifact'}_{artifact.id}"


def export_artifact(artifact: Artifact, fmt: str, out_dir: str | Path) -> Path:
    fmt = fmt.lower()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    name = _safe_name(artifact)

    if fmt in ("md", "markdown"):
        p = out_dir / f"{name}.md"
        p.write_text(to_markdown(artifact), encoding="utf-8")
        return p
    if fmt == "html":
        p = out_dir / f"{name}.html"
        p.write_text(to_html(artifact), encoding="utf-8")
        return p
    if fmt == "docx":
        return to_docx(artifact, out_dir / f"{name}.docx")
    if fmt == "pdf":
        return to_pdf(artifact, out_dir / f"{name}.pdf")
    if fmt == "pptx":
        return to_pptx(artifact, out_dir / f"{name}.pptx")
    raise ValueError(f"Unsupported format: {fmt}")
