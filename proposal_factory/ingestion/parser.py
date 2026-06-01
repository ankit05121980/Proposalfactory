"""Parse uploaded input documents into :class:`InputDocument` models.

Supports plain text, markdown, and ``.docx`` files. The parser classifies the
document type from filename/content heuristics and extracts candidate
requirement statements so downstream generators can build a traceable response.
"""

from __future__ import annotations

import io
import re

from ..models import InputDocument, InputDocumentType

_TYPE_HINTS: list[tuple[InputDocumentType, tuple[str, ...]]] = [
    (InputDocumentType.RFP, ("rfp", "request for proposal")),
    (InputDocumentType.RFI, ("rfi", "request for information")),
    (InputDocumentType.RFQ, ("rfq", "request for quote", "request for quotation")),
    (InputDocumentType.SOW, ("sow", "statement of work")),
    (InputDocumentType.BRD, ("brd", "business requirements")),
    (InputDocumentType.FRD, ("frd", "functional requirements")),
    (InputDocumentType.EXISTING_PROPOSAL, ("proposal",)),
    (InputDocumentType.ARCHITECTURE, ("architecture",)),
    (InputDocumentType.SECURITY, ("security",)),
    (InputDocumentType.COMPLIANCE, ("compliance",)),
    (InputDocumentType.CLIENT_REQUIREMENTS, ("requirement",)),
]

_REQUIREMENT_RE = re.compile(
    r"(?:^|\n)\s*(?:[-*\u2022]|\d+[\.\)]|REQ[-\s]?\d+[:\.]?|[A-Z]{2,5}-\d+[:\.]?)?\s*"
    r"([^\n]*?\b(?:shall|must|should|will|require[sd]?|needs? to|expected to|responsible for)\b[^\n]*)",
    re.IGNORECASE,
)


def _classify(filename: str, text: str) -> InputDocumentType:
    haystack = f"{filename}\n{text[:2000]}".lower()
    for dtype, hints in _TYPE_HINTS:
        if any(h in haystack for h in hints):
            return dtype
    return InputDocumentType.OTHER


def _extract_requirements(text: str) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for m in _REQUIREMENT_RE.finditer(text):
        req = m.group(1).strip(" \t-*\u2022")
        req = re.sub(r"\s+", " ", req)
        if 12 <= len(req) <= 400 and req.lower() not in seen:
            seen.add(req.lower())
            out.append(req)
    return out[:200]


def _docx_to_text(data: bytes) -> str:
    try:
        from docx import Document  # type: ignore
    except Exception:  # pragma: no cover
        return ""
    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text for c in row.cells))
    return "\n".join(parts)


class DocumentParser:
    """Parses raw bytes / text into structured :class:`InputDocument`."""

    def parse(self, filename: str, data: bytes) -> InputDocument:
        if filename.lower().endswith(".docx"):
            text = _docx_to_text(data)
        else:
            text = data.decode("utf-8", errors="replace")
        return self.from_text(filename, text)

    def from_text(self, filename: str, text: str) -> InputDocument:
        dtype = _classify(filename, text)
        reqs = _extract_requirements(text)
        return InputDocument(
            type=dtype,
            filename=filename or "document.txt",
            text=text,
            requirements=reqs,
            metadata={"length": len(text), "requirement_count": len(reqs)},
        )


_parser = DocumentParser()


def parse_bytes(filename: str, data: bytes) -> InputDocument:
    return _parser.parse(filename, data)


def parse_text(filename: str, text: str) -> InputDocument:
    return _parser.from_text(filename, text)
