"""Runtime configuration for the Proposal Factory platform.

Configuration is environment-driven so the same code base runs both fully
offline (deterministic content engine) and connected to a real LLM provider
(OpenAI-compatible endpoint) when credentials are present.
"""

from __future__ import annotations

import os
import tempfile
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


def _default_data_dir() -> Path:
    """Resolve a writable data directory.

    Honours ``PF_DATA_DIR`` when set. On serverless platforms (Vercel/AWS
    Lambda) the working directory is read-only, so we default to a temp dir.
    """

    explicit = os.getenv("PF_DATA_DIR")
    if explicit:
        return Path(explicit).resolve()
    if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        return Path(tempfile.gettempdir()) / "proposal-factory-data"
    return Path("data").resolve()


@dataclass
class Settings:
    """Platform settings resolved from environment variables."""

    # Storage ---------------------------------------------------------------
    data_dir: Path = field(default_factory=lambda: _default_data_dir())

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
        # Serverless / read-only filesystems (e.g. Vercel) only allow writes to
        # a temp directory. If the configured data dir is not writable, fall
        # back to a writable temp location so the platform still runs.
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            self.data_dir = Path(tempfile.gettempdir()) / "proposal-factory-data"
            self.data_dir.mkdir(parents=True, exist_ok=True)
        for sub in ("artifacts", "uploads", "exports", "index"):
            try:
                (self.data_dir / sub).mkdir(parents=True, exist_ok=True)
            except OSError:
                pass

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
