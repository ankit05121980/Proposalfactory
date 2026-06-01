"""Minimal markdown block parser shared by DOCX/PDF exporters.

Parses a markdown string into a flat list of block tuples so the binary
exporters (which cannot consume HTML easily) can render structured output.
Supported blocks: heading, paragraph, bullet, ordered, table, quote, code.
"""

from __future__ import annotations

import re

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_BULLET = re.compile(r"^\s*[-*\u2022]\s+(.*)$")
_ORDERED = re.compile(r"^\s*\d+[\.\)]\s+(.*)$")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}.*$")


def _is_table_row(line: str) -> bool:
    return line.strip().startswith("|") or line.count("|") >= 2


def _split_row(line: str) -> list[str]:
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def parse_blocks(text: str) -> list[tuple[str, object]]:
    lines = text.splitlines()
    blocks: list[tuple[str, object]] = []
    i = 0
    n = len(lines)
    para: list[str] = []

    def flush_para() -> None:
        nonlocal para
        if para:
            blocks.append(("p", " ".join(para).strip()))
            para = []

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            flush_para()
            i += 1
            continue

        # Code fence
        if stripped.startswith("```"):
            flush_para()
            lang = stripped[3:].strip()
            buf: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            blocks.append(("code", (lang, "\n".join(buf))))
            continue

        m = _HEADING.match(stripped)
        if m:
            flush_para()
            blocks.append(("h", (len(m.group(1)), m.group(2).strip())))
            i += 1
            continue

        if stripped.startswith(">"):
            flush_para()
            blocks.append(("quote", stripped.lstrip("> ").strip()))
            i += 1
            continue

        # Table: a row followed by a separator row
        if _is_table_row(line) and i + 1 < n and _TABLE_SEP.match(lines[i + 1]):
            flush_para()
            header = _split_row(line)
            rows = []
            i += 2
            while i < n and _is_table_row(lines[i]) and lines[i].strip():
                rows.append(_split_row(lines[i]))
                i += 1
            blocks.append(("table", (header, rows)))
            continue

        m = _BULLET.match(line)
        if m:
            flush_para()
            blocks.append(("bullet", m.group(1).strip()))
            i += 1
            continue

        m = _ORDERED.match(line)
        if m:
            flush_para()
            blocks.append(("ordered", m.group(1).strip()))
            i += 1
            continue

        para.append(stripped)
        i += 1

    flush_para()
    return blocks


_INLINE = re.compile(r"\*\*(.+?)\*\*|__(.+?)__|\*(.+?)\*|`(.+?)`")


def strip_inline(text: str) -> str:
    """Remove markdown inline markers (for plain-text renderers)."""

    return _INLINE.sub(lambda m: next(g for g in m.groups() if g is not None), text)
