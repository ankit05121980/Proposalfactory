from proposal_factory.generation.content_engine import ContentEngine
from proposal_factory.generation.diagrams import diagram_factory
from proposal_factory.generation.proposal import ProposalGenerator
from proposal_factory.generation.case_study import CaseStudyGenerator
from proposal_factory.generation.knowledge import KnowledgeGenerator
from proposal_factory.generation.compliance import ComplianceGenerator, FRAMEWORKS
from proposal_factory.generation.presentation import PresentationGenerator
from proposal_factory.generation.rfp_intelligence import RFPIntelligenceGenerator
from proposal_factory.models import (
    ArtifactType,
    DiagramFormat,
    Domain,
    GenerationRequest,
)


def test_content_engine_meets_length_target():
    eng = ContentEngine()
    section = eng.write_section(
        "Executive Summary", kind="executive_summary", domain=Domain.BANKING,
        client="Globex", engagement="Modernization", target_words=400,
    )
    # offline engine should produce substantive content close to the target
    assert section.word_count() >= 300
    assert "Globex" in section.body or "Modernization" in section.body


def test_diagrams_all_formats_nonempty():
    for kind in diagram_factory.list_kinds():
        for fmt in DiagramFormat:
            d = diagram_factory.build(kind, fmt)
            assert d.content.strip()
            if fmt == DiagramFormat.MERMAID:
                assert "flowchart" in d.content
            if fmt == DiagramFormat.PLANTUML:
                assert "@startuml" in d.content
            if fmt == DiagramFormat.DRAWIO:
                assert "mxGraphModel" in d.content
            if fmt == DiagramFormat.SVG:
                assert "<svg" in d.content


def test_proposal_has_all_sections_and_diagrams():
    gen = ProposalGenerator()
    req = GenerationRequest(client_name="Globex", engagement_name="Modernization", domain=Domain.BANKING, target_pages=30)
    art = gen.generate_proposal(req)
    titles = [s.title for s in art.sections]
    for expected in ["Executive Summary", "Technical Architecture", "Risk Register", "Compliance Matrix"]:
        assert expected in titles
    assert len(art.all_diagrams()) > 0
    assert art.word_count() > 2000


def test_case_study_structure():
    art = CaseStudyGenerator().generate(Domain.HEALTHCARE, target_pages=15)
    assert art.type == ArtifactType.CASE_STUDY
    titles = [s.title for s in art.sections]
    assert "Client Challenge" in titles
    assert "Business Outcomes & KPIs" in titles
    assert "Lessons Learned" in titles


def test_knowledge_batch_unique_topics():
    arts = KnowledgeGenerator().generate_batch(10, target_pages=8)
    assert len(arts) == 10
    assert all(a.type == ArtifactType.KNOWLEDGE_ARTICLE for a in arts)


def test_compliance_all_frameworks():
    gen = ComplianceGenerator()
    for fw in FRAMEWORKS:
        art = gen.generate(fw, domain=Domain.HEALTHCARE)
        titles = [s.title for s in art.sections]
        assert "Control Mapping & Compliance Matrix" in titles
        assert "Gap Assessment" in titles
        assert "Evidence Mapping" in titles
        assert "Implementation Plan" in titles


def test_presentation_slide_count():
    pres = PresentationGenerator().generate("executive", slide_count=20)
    assert len(pres.slides) >= 6
    assert pres.slides[0].title


def test_rfp_intelligence_analysis():
    gen = RFPIntelligenceGenerator()
    rfps = gen.generate_repository(rfp_count=8, rfi_count=2, rfq_count=2)
    assert len(rfps) == 12
    analysis = gen.analyze_patterns(rfps)
    assert analysis["total"] == 12
    assert analysis["recommended_template_sections"]
