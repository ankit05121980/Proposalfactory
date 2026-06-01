"""High-level content engine.

Wraps the :class:`LLMProvider` to produce section prose. It computes a target
word count from a desired page count and asks the provider (real model or
offline engine) to write the section, supplying structured context hints.
"""

from __future__ import annotations

from ..config import Settings, get_settings
from ..llm import get_provider
from ..models import Domain, Section

_SYSTEM = (
    "You are a principal management and technology consultant writing for a "
    "Fortune-500 client. Produce precise, structured, executive-grade content "
    "(in markdown) of the requested length. Write substantive prose, tables and "
    "concrete recommendations -- never outlines or placeholders."
)


class ContentEngine:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.provider = get_provider(self.settings)

    def words_for_pages(self, pages: float) -> int:
        return int(pages * self.settings.words_per_page)

    def write_section(
        self,
        title: str,
        *,
        kind: str = "generic",
        domain: Domain | str = Domain.GENERAL,
        client: str = "the client",
        engagement: str = "the engagement",
        target_words: int = 350,
        requirements: list[str] | None = None,
        topic: str | None = None,
        level: int = 2,
    ) -> Section:
        domain_name = domain.value if isinstance(domain, Domain) else str(domain)
        context = {
            "kind": kind,
            "domain": domain_name,
            "client": client,
            "engagement": engagement,
            "target_words": target_words,
            "heading": title,
            "requirements": requirements or [],
            "topic": topic,
        }
        prompt = (
            f"Write the '{title}' section for {client}'s {engagement} in the "
            f"{domain_name} sector. Target approximately {target_words} words. "
            f"Use markdown with a clear heading, paragraphs and tables where useful."
        )
        if requirements:
            prompt += "\n\nKey requirements to address:\n" + "\n".join(
                f"- {r}" for r in requirements[:12]
            )
        resp = self.provider.complete(
            prompt, system=_SYSTEM, max_tokens=min(4096, int(target_words * 2)), context=context
        )
        body = resp.text.strip()
        # Strip a duplicated leading heading if present so we control levels.
        body = self._normalize_heading(body, title)
        return Section(title=title, body=body, level=level)

    def _normalize_heading(self, body: str, title: str) -> str:
        lines = body.splitlines()
        if lines and lines[0].lstrip("#").strip().lower() == title.lower():
            lines = lines[1:]
            while lines and not lines[0].strip():
                lines.pop(0)
        return "\n".join(lines).strip()
