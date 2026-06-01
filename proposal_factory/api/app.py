"""FastAPI application exposing the Proposal Factory platform."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from ..config import get_settings
from ..agents.orchestrator import AgentOrchestrator
from ..generation.case_study import CaseStudyGenerator
from ..generation.compliance import ComplianceGenerator, FRAMEWORKS
from ..generation.knowledge import KnowledgeGenerator
from ..generation.presentation import PresentationGenerator
from ..generation.rfp_intelligence import RFPIntelligenceGenerator
from ..export import export_artifact, EXPORT_FORMATS, to_html
from ..ingestion import parse_text, parse_bytes
from ..llm import get_provider
from ..models import ArtifactType, Domain, GenerationRequest, InputDocument
from ..repository import Repository
from .schemas import (
    CaseStudyRequest,
    ComplianceRequest,
    ExpandRequest,
    GenerateRequest,
    KnowledgeRequest,
    PresentationRequest,
)

_HERE = Path(__file__).resolve().parent
_WEB = _HERE.parent / "web"


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Proposal Factory",
        description="AI-Powered Enterprise Proposal Factory and Knowledge Intelligence Platform",
        version="0.1.0",
    )

    repo = Repository(settings)
    repo.load()
    orchestrator = AgentOrchestrator(repo.content)
    templates = Jinja2Templates(directory=str(_WEB / "templates"))

    if (_WEB / "static").exists():
        app.mount("/static", StaticFiles(directory=str(_WEB / "static")), name="static")

    app.state.repo = repo
    app.state.orchestrator = orchestrator

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        return templates.TemplateResponse(request, "index.html", {})

    # ------------------------------------------------------------------
    # Meta
    # ------------------------------------------------------------------
    @app.get("/api/health")
    def health():
        provider = get_provider(settings)
        return {
            "status": "ok",
            "llm_connected": provider.connected,
            "mode": "llm" if provider.connected else "offline-engine",
            "model": settings.llm_model if provider.connected else "offline-engine",
        }

    @app.get("/api/agents")
    def agents():
        team = []
        for agent in (
            orchestrator.proposal,
            orchestrator.architecture,
            orchestrator.compliance,
            orchestrator.writer,
            orchestrator.case_study,
            orchestrator.presentation,
            orchestrator.knowledge,
            orchestrator.estimator,
            orchestrator.reviewer,
        ):
            team.append({"name": agent.name, "role": agent.role})
        return {"agents": team}

    @app.get("/api/stats")
    def stats():
        s = repo.stats()
        return {
            "total": s.total,
            "by_type": s.by_type,
            "by_domain": s.by_domain,
            "targets": vars(repo.targets),
            "targets_met": s.targets_met,
            "search_index": repo.search.size,
            "graph": {"nodes": repo.search.graph.node_count, "edges": repo.search.graph.edge_count},
        }

    @app.get("/api/domains")
    def domains():
        return {
            "domains": [d.value for d in Domain],
            "artifact_types": [t.value for t in ArtifactType],
            "frameworks": FRAMEWORKS,
            "export_formats": EXPORT_FORMATS,
        }

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    @app.post("/api/generate")
    def generate(req: GenerateRequest):
        documents = [
            parse_text(d.filename, d.text) for d in req.documents if d.text.strip()
        ]
        gen_req = GenerationRequest(
            client_name=req.client_name,
            engagement_name=req.engagement_name,
            domain=req.domain,
            documents=documents,
            include=req.include,
            target_pages=req.target_pages,
            generate_presentation=req.generate_presentation,
            run_review=req.run_review,
        )
        pkg, log = orchestrator.build_package(gen_req)
        repo.add_many(pkg.artifacts)
        return {
            "package_id": pkg.id,
            "artifacts": [_artifact_summary(a) for a in pkg.artifacts],
            "orchestration": log.steps,
        }

    @app.post("/api/upload")
    async def upload(
        client_name: str = Form("Acme Corporation"),
        engagement_name: str = Form("Digital Transformation Programme"),
        domain: str = Form("General"),
        target_pages: int = Form(60),
        files: list[UploadFile] = File(default=[]),
    ):
        documents: list[InputDocument] = []
        for f in files:
            data = await f.read()
            documents.append(parse_bytes(f.filename or "document.txt", data))
        gen_req = GenerationRequest(
            client_name=client_name,
            engagement_name=engagement_name,
            domain=Domain(domain) if domain in {d.value for d in Domain} else Domain.GENERAL,
            documents=documents,
            target_pages=target_pages,
        )
        pkg, log = orchestrator.build_package(gen_req)
        repo.add_many(pkg.artifacts)
        return {
            "package_id": pkg.id,
            "parsed_documents": [
                {"filename": d.filename, "type": d.type.value, "requirements": len(d.requirements)}
                for d in documents
            ],
            "artifacts": [_artifact_summary(a) for a in pkg.artifacts],
            "orchestration": log.steps,
        }

    @app.post("/api/case-studies")
    def case_studies(req: CaseStudyRequest):
        gen = CaseStudyGenerator(repo.content)
        arts = gen.generate_batch(req.count, target_pages=req.target_pages) if req.count > 1 else [
            gen.generate(req.domain, target_pages=req.target_pages)
        ]
        repo.add_many(arts)
        return {"artifacts": [_artifact_summary(a) for a in arts]}

    @app.post("/api/knowledge")
    def knowledge(req: KnowledgeRequest):
        gen = KnowledgeGenerator(repo.content)
        arts = gen.generate_batch(req.count, target_pages=req.target_pages)
        repo.add_many(arts)
        return {"artifacts": [_artifact_summary(a) for a in arts]}

    @app.post("/api/compliance")
    def compliance(req: ComplianceRequest):
        if req.framework not in FRAMEWORKS:
            raise HTTPException(400, f"Unknown framework. Choose from {FRAMEWORKS}")
        gen = ComplianceGenerator(repo.content)
        art = gen.generate(req.framework, domain=req.domain, client=req.client_name)
        repo.add(art)
        return {"artifacts": [_artifact_summary(art)]}

    @app.post("/api/presentation")
    def presentation(req: PresentationRequest):
        gen = PresentationGenerator(repo.content)
        pres = gen.generate(
            req.deck_type,
            domain=req.domain,
            client=req.client_name,
            engagement=req.engagement_name,
            slide_count=req.slide_count,
        )
        art = gen.as_artifact(pres, req.domain)
        repo.add(art)
        return {"artifacts": [_artifact_summary(art)]}

    # ------------------------------------------------------------------
    # Repository / artifacts
    # ------------------------------------------------------------------
    @app.get("/api/artifacts")
    def list_artifacts(type: str | None = None, domain: str | None = None, limit: int = 100):
        items = repo.all()
        if type:
            items = [a for a in items if a.type.value == type]
        if domain:
            items = [a for a in items if a.domain.value == domain]
        items = sorted(items, key=lambda a: a.created_at, reverse=True)[:limit]
        return {"count": len(items), "artifacts": [_artifact_summary(a) for a in items]}

    @app.get("/api/artifacts/{artifact_id}")
    def get_artifact(artifact_id: str):
        art = repo.get(artifact_id)
        if not art:
            raise HTTPException(404, "Artifact not found")
        return art.model_dump(mode="json")

    @app.get("/api/artifacts/{artifact_id}/view", response_class=HTMLResponse)
    def view_artifact(artifact_id: str):
        art = repo.get(artifact_id)
        if not art:
            raise HTTPException(404, "Artifact not found")
        return HTMLResponse(to_html(art))

    @app.get("/api/artifacts/{artifact_id}/export/{fmt}")
    def download_artifact(artifact_id: str, fmt: str):
        art = repo.get(artifact_id)
        if not art:
            raise HTTPException(404, "Artifact not found")
        if fmt.lower() not in EXPORT_FORMATS:
            raise HTTPException(400, f"Unsupported format. Choose from {EXPORT_FORMATS}")
        path = export_artifact(art, fmt, settings.exports_dir)
        return FileResponse(str(path), filename=path.name)

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    @app.get("/api/search")
    def search(q: str, top_k: int = 10, mode: str = "semantic", type: str | None = None):
        filters = {"type": type} if type else None
        if mode == "graph":
            return repo.search.graph_search(q)
        hits = repo.search.semantic_search(q, top_k=top_k, filters=filters)
        return {
            "query": q,
            "mode": mode,
            "results": [
                {"id": h.id, "score": round(h.score, 4), **{k: h.metadata.get(k) for k in ("title", "type", "domain")}}
                for h in hits
            ],
        }

    # ------------------------------------------------------------------
    # Continuous expansion
    # ------------------------------------------------------------------
    @app.get("/api/gap-analysis")
    def gap_analysis():
        return repo.gap_analysis()

    @app.post("/api/expand")
    def expand(req: ExpandRequest):
        result = repo.expand(max_new=req.max_new)
        return result

    return app


def _artifact_summary(a) -> dict:
    return {
        "id": a.id,
        "type": a.type.value,
        "title": a.title,
        "domain": a.domain.value,
        "subtitle": a.subtitle,
        "pages": a.page_estimate(),
        "words": a.word_count(),
        "diagrams": len(a.all_diagrams()),
        "slides": len(a.presentation.slides) if a.presentation else 0,
        "review_score": a.review.score if a.review else None,
        "summary": a.summary,
        "tags": a.tags,
    }


app = create_app()
