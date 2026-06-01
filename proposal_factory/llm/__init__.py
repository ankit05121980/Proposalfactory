"""Pluggable LLM provider with a deterministic offline fallback."""

from .provider import LLMProvider, LLMResponse, get_provider

__all__ = ["LLMProvider", "LLMResponse", "get_provider"]
