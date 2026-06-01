"""AI-Powered Enterprise Proposal Factory and Knowledge Intelligence Platform.

A platform that automatically generates, reviews, enriches, and maintains
enterprise-grade proposals, RFP/RFI/RFQ responses, SOWs, solution design and
architecture documents, compliance responses, case studies, presentations and
reusable knowledge assets.

The package is organised into the following sub-systems:

* :mod:`proposal_factory.models`      -- domain models
* :mod:`proposal_factory.llm`         -- pluggable LLM provider + offline engine
* :mod:`proposal_factory.ingestion`   -- parsing of uploaded input documents
* :mod:`proposal_factory.generation`  -- content + artifact generators
* :mod:`proposal_factory.agents`      -- the AI agent team + orchestrator
* :mod:`proposal_factory.search`      -- semantic / vector / knowledge-graph search
* :mod:`proposal_factory.export`      -- DOCX / PDF / PPTX / HTML / Markdown exporters
* :mod:`proposal_factory.repository`  -- the knowledge & artifact repository
* :mod:`proposal_factory.api`         -- FastAPI application + web UI
"""

from .config import Settings, get_settings

__version__ = "0.1.0"

__all__ = ["Settings", "get_settings", "__version__"]
