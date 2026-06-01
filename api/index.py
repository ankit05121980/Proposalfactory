"""Vercel serverless entry point.

Vercel's Python runtime looks for an ASGI/WSGI ``app`` callable in this module.
We expose the FastAPI application from :mod:`proposal_factory`.

Note: Vercel functions are stateless and have a read-only filesystem (only
``/tmp`` is writable) and per-request time limits. The platform automatically
stores data under ``/tmp`` here, so on-the-fly generation works, but the
artifact repository does not persist across cold starts. For a persistent
deployment, run the container (see Dockerfile) or a long-lived host.
"""

import os
import sys
from pathlib import Path

# Ensure the project root is importable when bundled as a serverless function.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Keep generation snappy within serverless time limits unless overridden.
os.environ.setdefault("PF_WORDS_PER_PAGE", "350")

from proposal_factory.api import app  # noqa: E402

__all__ = ["app"]
