"""Runtime configuration for the Proposal Factory platform.

Configuration is environment-driven so the same code base runs both fully
offline (deterministic content engine) and connected to a real LLM provider
(OpenAI-compatible endpoint) when credentials are present.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass
class Settings:
    """Platform settings resolved from environment variables."""

    # Storage ---------------------------------------------------------------
    data_dir: Path = field(
        default_factory=lambda: Path(os.getenv("PF_DATA_DIR", "data")).resolve()
    )

    # LLM provider ----------------------------------------------------------
    # When ``llm_api_key`` is empty the platform falls back to the fully
    # deterministic offline content engine so it always produces real content.
    llm_provider: str = field(default_factory=lambda: os.getenv("PF_LLM_PROVIDER", "openai"))
    llm_base_url: str = field(
        default_factory=lambda: os.getenv("PF_LLM_BASE_URL", "https://api.openai.com/v1")
    )
    llm_api_key: str = field(default_factory=lambda: os.getenv("PF_LLM_API_KEY", os.getenv("OPENAI_API_KEY", "")))
    llm_model: str = field(default_factory=lambda: os.getenv("PF_LLM_MODEL", "gpt-4o-mini"))
    llm_max_tokens: int = field(default_factory=lambda: _env_int("PF_LLM_MAX_TOKENS", 2048))
    llm_timeout: int = field(default_factory=lambda: _env_int("PF_LLM_TIMEOUT", 60))
    llm_temperature: float = 0.4

    # Embeddings ------------------------------------------------------------
    embedding_dim: int = field(default_factory=lambda: _env_int("PF_EMBEDDING_DIM", 256))

    # Generation defaults ---------------------------------------------------
    # Target words-per-page used to translate a page target into word counts.
    words_per_page: int = field(default_factory=lambda: _env_int("PF_WORDS_PER_PAGE", 450))

    # Whether to attempt real LLM calls when an API key is present.
    use_llm: bool = field(default_factory=lambda: _env_bool("PF_USE_LLM", True))

    def __post_init__(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        for sub in ("artifacts", "uploads", "exports", "index"):
            (self.data_dir / sub).mkdir(parents=True, exist_ok=True)

    # Convenience -----------------------------------------------------------
    @property
    def llm_enabled(self) -> bool:
        return bool(self.use_llm and self.llm_api_key)

    @property
    def artifacts_dir(self) -> Path:
        return self.data_dir / "artifacts"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def index_dir(self) -> Path:
        return self.data_dir / "index"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""

    return Settings()
