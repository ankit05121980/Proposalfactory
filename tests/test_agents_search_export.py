from pathlib import Path

import pytest

from proposal_factory.agents.orchestrator import AgentOrchestrator
from proposal_factory.export import EXPORT_FORMATS, export_artifact
from proposal_factory.ingestion import parse_text
from proposal_factory.models import ArtifactType, Domain, GenerationRequest
from proposal_factory.repository import Repository
from proposal_factory.search import SearchEngine


def _request():
    doc = parse_text(
        "rfp.txt",
        "The system shall support real-time payments. The solution must be PCI-DSS compliant. "
        "Vendors should provide a migration plan and a testing strategy.",
    )
    return GenerationRequest(
        client_name="Globex Bank",
        engagement_name="Core Modernization",
        domain=Domain.BANKING,
        documents=[doc],
        target_pages=20,
        include=[ArtifactType.PROPOSAL, ArtifactType.ARCHITECTURE, ArtifactType.COMPLIANCE_RESPONSE],
    )


def test_ingestion_extracts_requirements_and_type():
    doc = parse_text("client_rfp.txt", "The vendor shall deliver. It must comply. Should integrate.")
    assert doc.type.value == "RFP"
    assert len(doc.requirements) >= 1


def test_orchestrator_no_duplicates_and_reviews():
    orch = AgentOrchestrator()
    pkg, log = orch.build_package(_request())
    ids = [a.id for a in pkg.artifacts]
    assert len(ids) == len(set(ids)), "no duplicate artifacts"
    # proposal + architecture + 7 compliance + presentation
    assert len(pkg.artifacts) >= 10
    assert all(a.review is not None for a in pkg.artifacts)
    assert len(orch.agents()) == 9


@pytest.mark.parametrize("fmt", EXPORT_FORMATS)
def test_exporters_produce_files(tmp_path: Path, fmt):
    orch = AgentOrchestrator()
    req = _request()
    req.include = [ArtifactType.PROPOSAL]
    pkg, _ = orch.build_package(req)
    proposal = pkg.by_type(ArtifactType.PROPOSAL)[0]
    out = export_artifact(proposal, fmt, tmp_path)
    assert out.exists() and out.stat().st_size > 200


def test_search_engine_semantic_and_graph():
    eng = SearchEngine()
    orch = AgentOrchestrator()
    req = _request()
    req.include = [ArtifactType.PROPOSAL, ArtifactType.ARCHITECTURE]
    pkg, _ = orch.build_package(req)
    eng.index_many(pkg.artifacts)
    hits = eng.semantic_search("zero trust security architecture", top_k=3)
    assert hits and hits[0].score > 0
    graph = eng.graph_search("Banking")
    assert "matches" in graph


def test_repository_expansion_and_persistence():
    repo = Repository()
    before = len(repo)
    result = repo.expand(max_new=12)
    assert result["produced"] == 12
    assert len(repo) == before + 12
    # reload from disk into a fresh repo
    repo2 = Repository()
    loaded = repo2.load()
    assert loaded >= 12
    stats = repo2.stats()
    assert stats.total >= 12
    gap = repo2.gap_analysis()
    assert "missing_frameworks" in gap
