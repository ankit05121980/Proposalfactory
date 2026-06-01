"""Command-line interface for the Proposal Factory platform."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import get_settings
from .agents.orchestrator import AgentOrchestrator
from .export import EXPORT_FORMATS, export_artifact
from .ingestion import parse_bytes
from .models import ArtifactType, Domain, GenerationRequest, InputDocument
from .repository import Repository


def _domain(value: str) -> Domain:
    try:
        return Domain(value)
    except ValueError:
        for d in Domain:
            if d.value.lower() == value.lower() or d.name.lower() == value.lower():
                return d
    raise argparse.ArgumentTypeError(f"Unknown domain: {value}")


def _export_all(artifacts, fmts, out_dir):
    out_dir = Path(out_dir)
    written = []
    for a in artifacts:
        for fmt in fmts:
            p = export_artifact(a, fmt, out_dir)
            written.append(p)
    return written


def cmd_serve(args) -> int:
    import uvicorn

    uvicorn.run("proposal_factory.api:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def cmd_generate(args) -> int:
    documents: list[InputDocument] = []
    for fp in args.input or []:
        p = Path(fp)
        if p.exists():
            documents.append(parse_bytes(p.name, p.read_bytes()))
        else:
            print(f"warning: input not found: {fp}", file=sys.stderr)

    include = [ArtifactType(t) for t in args.include] if args.include else []
    req = GenerationRequest(
        client_name=args.client,
        engagement_name=args.engagement,
        domain=_domain(args.domain),
        documents=documents,
        include=include,
        target_pages=args.pages,
    )
    orch = AgentOrchestrator()
    pkg, log = orch.build_package(req)

    print(f"\nGenerated package {pkg.id} with {len(pkg.artifacts)} artifacts:\n")
    for a in pkg.artifacts:
        score = f"{a.review.score:.0f}" if a.review else "-"
        print(f"  - [{a.type.value}] {a.title}  (~{a.page_estimate()}p, {a.word_count():,}w, review {score})")

    print("\nAgent collaboration log:")
    for s in log.steps:
        print(f"  · {s['agent']}: {s['summary']}")

    fmts = args.format or ["md"]
    written = _export_all(pkg.artifacts, fmts, args.out)
    print(f"\nExported {len(written)} files to {args.out}")
    if args.persist:
        repo = Repository()
        repo.load()
        repo.add_many(pkg.artifacts)
        print(f"Persisted to repository ({len(repo)} total artifacts).")
    return 0


def cmd_seed(args) -> int:
    repo = Repository()
    repo.load()
    print(f"Seeding repository (currently {len(repo)} artifacts)…")
    res = repo.expand_until(target_documents=args.documents, batch=args.batch, max_iterations=args.max_iterations)
    stats = repo.stats()
    print(f"Repository now holds {res['total']} artifacts after {res['iterations']} iterations.")
    print("By type:")
    for k, v in sorted(stats.by_type.items()):
        print(f"  {k}: {v}")
    print("Targets met:", {k: v for k, v in stats.targets_met.items()})
    return 0


def cmd_expand(args) -> int:
    repo = Repository()
    repo.load()
    res = repo.expand(max_new=args.count)
    print(f"Produced {res['produced']} artifacts {res['types']}. Repository total: {res['repository_total']}.")
    return 0


def cmd_stats(args) -> int:
    repo = Repository()
    n = repo.load()
    stats = repo.stats()
    print(f"Loaded {n} artifacts. Total: {stats.total}")
    print("By type:")
    for k, v in sorted(stats.by_type.items()):
        print(f"  {k}: {v}")
    print("By domain:")
    for k, v in sorted(stats.by_domain.items()):
        print(f"  {k}: {v}")
    print("Targets met:", stats.targets_met)
    gap = repo.gap_analysis()
    print("Missing domains:", gap["missing_domains"])
    print("Missing frameworks:", gap["missing_frameworks"])
    return 0


def cmd_search(args) -> int:
    repo = Repository()
    repo.load()
    hits = repo.search.semantic_search(args.query, top_k=args.top_k)
    if not hits:
        print("No results (is the repository seeded?).")
        return 0
    for h in hits:
        print(f"  {h.score:.3f}  [{h.metadata.get('type')}] {h.metadata.get('title')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="proposal-factory", description="AI Enterprise Proposal Factory")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("serve", help="Run the web application")
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--reload", action="store_true")
    s.set_defaults(func=cmd_serve)

    g = sub.add_parser("generate", help="Generate a proposal package")
    g.add_argument("--client", default="Acme Corporation")
    g.add_argument("--engagement", default="Digital Transformation Programme")
    g.add_argument("--domain", default="General")
    g.add_argument("--pages", type=int, default=60)
    g.add_argument("--input", nargs="*", help="Input document paths (RFP/RFI/SOW/...)")
    g.add_argument("--include", nargs="*", help="Artifact types to include")
    g.add_argument("--format", nargs="*", choices=EXPORT_FORMATS, help="Export formats")
    g.add_argument("--out", default=str(get_settings().exports_dir))
    g.add_argument("--persist", action="store_true", help="Persist artifacts to the repository")
    g.set_defaults(func=cmd_generate)

    sd = sub.add_parser("seed", help="Grow the repository toward target volumes")
    sd.add_argument("--documents", type=int, default=1000)
    sd.add_argument("--batch", type=int, default=100)
    sd.add_argument("--max-iterations", type=int, default=200)
    sd.set_defaults(func=cmd_seed)

    e = sub.add_parser("expand", help="Run a single expansion iteration")
    e.add_argument("--count", type=int, default=50)
    e.set_defaults(func=cmd_expand)

    st = sub.add_parser("stats", help="Show repository statistics and gaps")
    st.set_defaults(func=cmd_stats)

    se = sub.add_parser("search", help="Semantic search over the repository")
    se.add_argument("query")
    se.add_argument("--top-k", type=int, default=10)
    se.set_defaults(func=cmd_search)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
