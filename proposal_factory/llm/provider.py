"""LLM provider abstraction.

The platform is designed to run in two modes:

* **Connected** -- an OpenAI-compatible chat-completions endpoint is configured
  via environment variables. Generated prose is produced by the model and can
  reach the McKinsey/Accenture quality bar described in the brief.
* **Offline** -- no API key is configured. The provider transparently falls
  back to a high-quality deterministic engine that assembles real, structured,
  enterprise-grade prose from a curated knowledge base. This guarantees the
  platform always produces substantial content (not outlines) even with no
  network access or credentials.

Calling code never needs to know which mode is active; it simply asks the
provider for content via :meth:`LLMProvider.complete`.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from ..config import Settings, get_settings
from .offline_engine import OfflineEngine


@dataclass
class LLMResponse:
    text: str
    model: str
    offline: bool = False


class LLMProvider:
    """Wraps either a real LLM endpoint or the offline engine."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.offline = OfflineEngine(self.settings)

    @property
    def connected(self) -> bool:
        return self.settings.llm_enabled

    def complete(
        self,
        prompt: str,
        *,
        system: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
        context: dict | None = None,
    ) -> LLMResponse:
        """Return a completion for ``prompt``.

        ``context`` carries structured hints (artifact type, section title,
        domain, target word count, ...) that the offline engine uses to produce
        relevant content. The same hints are folded into the prompt for real
        models.
        """

        if self.connected:
            try:
                text = self._remote_complete(
                    prompt,
                    system=system,
                    max_tokens=max_tokens or self.settings.llm_max_tokens,
                    temperature=temperature
                    if temperature is not None
                    else self.settings.llm_temperature,
                )
                return LLMResponse(text=text, model=self.settings.llm_model, offline=False)
            except Exception:  # pragma: no cover - network failures fall back
                pass
        text = self.offline.generate(prompt, context=context or {})
        return LLMResponse(text=text, model="offline-engine", offline=True)

    # ------------------------------------------------------------------
    def _remote_complete(
        self,
        prompt: str,
        *,
        system: str | None,
        max_tokens: int,
        temperature: float,
    ) -> str:
        url = self.settings.llm_base_url.rstrip("/") + "/chat/completions"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.settings.llm_model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.settings.llm_api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.settings.llm_timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"].strip()


_PROVIDER: LLMProvider | None = None


def get_provider(settings: Settings | None = None) -> LLMProvider:
    global _PROVIDER
    if _PROVIDER is None or settings is not None:
        _PROVIDER = LLMProvider(settings)
    return _PROVIDER
