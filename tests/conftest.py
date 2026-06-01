import os
import tempfile

import pytest


@pytest.fixture(scope="session", autouse=True)
def _isolated_data_dir():
    """Point the platform at a throwaway data dir for the whole test session."""

    tmp = tempfile.mkdtemp(prefix="pf-test-")
    os.environ["PF_DATA_DIR"] = tmp
    # Ensure offline mode regardless of ambient env.
    os.environ.pop("PF_LLM_API_KEY", None)
    os.environ.pop("OPENAI_API_KEY", None)
    os.environ["PF_USE_LLM"] = "false"
    yield tmp
