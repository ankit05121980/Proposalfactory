# Proposal Factory

**An AI-Powered Enterprise Proposal Factory and Knowledge Intelligence Platform.**

Proposal Factory automatically generates, reviews, enriches and maintains
enterprise-grade proposals, RFP/RFI/RFQ responses, SOWs, solution-design and
architecture documents, compliance responses, case studies, presentations and
reusable knowledge assets. It behaves like an integrated **AI Pre-Sales /
Solution Architect / Proposal / Technical-Writer / Knowledge-Management team**.

The platform runs **fully offline** out of the box using a deterministic,
knowledge-base–driven content engine (so it always produces real, substantial
content — not outlines), and transparently upgrades to a real LLM when an
OpenAI-compatible endpoint is configured.

---

## Highlights

| Capability | What it does |
|---|---|
| **Document Generation Engine** | Builds full proposal packages: Executive Summary, Understanding of Requirements, Current/Future State, Solution & Technical/Application/Data/Security/Integration/Cloud Architecture, Roadmap, Project Plan, Migration, Testing, Support, Risk Register, Assumptions, Dependencies, Commercials, Compliance Matrix. |
| **Architecture & Diagrams** | Business / Application / Data / Cloud / Infrastructure / Network / Security / AI architectures, each emitted as **PlantUML, Mermaid, Draw.io XML and SVG** (editable). |
| **Case Study Factory** | Generates enterprise case studies across Banking, Healthcare, Government, Telecom, Retail, Insurance, Manufacturing, Logistics (Challenge → Architecture → Implementation → Stack → Outcomes/KPIs → Lessons). |
| **Knowledge Repository** | Reusable knowledge articles across Cloud, Data, AI, Cybersecurity, DevOps, ERP, CRM, App Modernization, Digital Transformation. |
| **Compliance Response Engine** | SOC2, ISO27001, HIPAA, PCI-DSS, NIST, FedRAMP, GDPR — control mapping, gap assessment, evidence mapping, implementation plan. |
| **AI Architect Reviewer** | Reviews every artifact: scores quality, finds gaps, suggests improvements, adds best-practice callouts, references and industry benchmarks. |
| **Presentation Factory** | Executive / Architecture / Proposal / Discovery decks with editable diagrams and speaker notes. |
| **RFP Intelligence** | Generates a corpus of sample RFPs/RFIs/RFQs, analyses patterns and recommends reusable templates and content. |
| **Enterprise Search** | Semantic / vector search, knowledge-graph search, and scoped proposal/case-study search. |
| **Continuous Expansion** | Gap analysis + automatic generation loop that grows the repository toward target volumes. |
| **Output Formats** | **DOCX, PDF, PPTX, Markdown, HTML** — all downloadable. |

### The AI Agent Team

The orchestrator coordinates nine specialised agents that collaborate
automatically: **Proposal, Architecture, Compliance, Technical Writer,
Case Study, Presentation, Knowledge, Estimator** and **Reviewer**.

---

## Quick start

```bash
# 1. Create a virtual environment and install
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 2. Run the web application
python -m proposal_factory serve --port 8000
# open http://localhost:8000
```

The UI lets you generate proposal packages (paste RFP text or upload files),
browse the artifact library, run enterprise search, drive the case-study /
knowledge / compliance / presentation factories, inspect the agent team, and
run continuous-expansion iterations.


## Local deployment

Pick whichever you prefer — all three serve the UI at `http://localhost:8000`.

### Option A — one-line bootstrap script (recommended)

```bash
./run.sh                 # creates .venv, installs deps, serves on :8000
PORT=9000 ./run.sh       # custom port
./run.sh --reload        # dev mode with autoreload
```

### Option B — manual virtualenv

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m proposal_factory serve --port 8000
```

### Option C — Docker

```bash
docker compose up --build        # http://localhost:8000, data persisted in a volume
# or without compose:
docker build -t proposal-factory .
docker run --rm -p 8000:8000 -v "$PWD/data:/data" proposal-factory
```

Then open <http://localhost:8000>. The header badge shows **Offline engine**
(no key needed) or **LLM** when a provider is configured. Interactive API docs
are at <http://localhost:8000/docs>.


## Deploy to Vercel

The repo includes `vercel.json` and a serverless entry point at `api/index.py`,
so it deploys to Vercel as a Python serverless function.

**One-click:** [![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/ankit05121980/Proposalfactory)

**Or via the CLI:**

```bash
npm i -g vercel
vercel            # preview deploy (link/create the project when prompted)
vercel --prod     # production deploy
```

To use a real LLM on Vercel, add Project → Settings → Environment Variables:
`PF_LLM_API_KEY`, `PF_LLM_BASE_URL`, `PF_LLM_MODEL`. Otherwise it runs in
offline-engine mode.

> **Serverless caveats.** Vercel functions are **stateless** with a **read-only
> filesystem** (only `/tmp` is writable) and **per-request time limits**
> (`maxDuration` is set to 60s in `vercel.json`). On-the-fly generation, export,
> search and the full UI work, but the artifact **repository does not persist**
> across cold starts, and very large packages (e.g. 300-page documents) may
> exceed the time limit. For a persistent, long-running deployment use the
> Docker image or a host like Render / Railway / Fly.io.

---

## Command line

```bash
# Generate a full package from an RFP and export to multiple formats
python -m proposal_factory generate \
  --client "Globex Bank" --engagement "Core Modernization" \
  --domain Banking --pages 60 \
  --input path/to/rfp.txt path/to/security_requirements.txt \
  --include Proposal "Architecture Document" "Compliance Response" \
  --format md pdf docx pptx --persist

# Grow the repository toward target volumes (continuous expansion)
python -m proposal_factory seed --documents 1000 --batch 100

# Run a single expansion iteration
python -m proposal_factory expand --count 200

# Repository statistics, targets and gap analysis
python -m proposal_factory stats

# Semantic search across the repository
python -m proposal_factory search "zero-trust security for payments"
```

---

## HTTP API

`python -m proposal_factory serve` exposes a FastAPI app (docs at `/docs`):

| Method & path | Purpose |
|---|---|
| `GET  /api/health` | Mode (offline-engine vs LLM) and model |
| `GET  /api/agents` | The AI agent team |
| `GET  /api/domains` | Domains, artifact types, frameworks, formats |
| `POST /api/generate` | Generate a proposal package from inline documents |
| `POST /api/upload` | Generate from uploaded files (txt/md/docx) |
| `POST /api/case-studies` `/api/knowledge` `/api/compliance` `/api/presentation` | Factory endpoints |
| `GET  /api/artifacts` | List / filter artifacts |
| `GET  /api/artifacts/{id}/view` | Render an artifact as HTML |
| `GET  /api/artifacts/{id}/export/{fmt}` | Download (`md`/`html`/`docx`/`pdf`/`pptx`) |
| `GET  /api/search` | Semantic / vector / graph search |
| `GET  /api/gap-analysis` | Missing industries / technologies / frameworks |
| `POST /api/expand` | Run a continuous-expansion iteration |
| `GET  /api/stats` | Repository totals and target progress |

---

## Connecting a real LLM (optional)

The platform works fully offline. To use a real model for the highest-quality
prose, set environment variables (OpenAI-compatible Chat Completions API):

```bash
export PF_LLM_API_KEY=sk-...          # or OPENAI_API_KEY
export PF_LLM_BASE_URL=https://api.openai.com/v1
export PF_LLM_MODEL=gpt-4o-mini
```

`GET /api/health` reports `"mode": "llm"` when a key is detected. If a request
to the model fails, the platform automatically falls back to the offline engine.

### Other configuration

| Variable | Default | Meaning |
|---|---|---|
| `PF_DATA_DIR` | `data` | Where artifacts, exports, uploads and the index live |
| `PF_WORDS_PER_PAGE` | `450` | Words-per-page used to translate page targets |
| `PF_EMBEDDING_DIM` | `256` | Dimensionality of search embeddings |
| `PF_USE_LLM` | `true` | Set `false` to force offline mode |

---

## Architecture

```
proposal_factory/
├── config.py            # environment-driven settings
├── models/              # pydantic domain models (artifacts, sections, diagrams…)
├── llm/                 # provider abstraction + offline content engine + knowledge base
├── ingestion/           # parse RFP/RFI/SOW/BRD… and extract requirements
├── generation/          # content engine, diagrams, proposal/case-study/knowledge/
│                        #   compliance/presentation/RFP-intelligence generators
├── agents/              # 9-agent team + orchestrator (collaborate automatically)
├── search/              # embeddings, vector store, knowledge graph, search engine
├── export/              # DOCX / PDF / PPTX / HTML / Markdown exporters
├── repository.py        # persistence + search indexing + continuous expansion
├── api/                 # FastAPI app + schemas
├── web/                 # modern single-page UI (templates + static)
└── cli.py               # command-line interface
```

### How offline content stays substantial

The offline engine composes real, structured, enterprise-grade markdown from a
curated knowledge base (`llm/knowledge_base.py`) covering industry drivers,
regulations, systems, KPIs, technology stacks, delivery principles, risks,
assumptions and dependencies. Output is deterministic per section (seeded RNG)
yet varied across a document, and is expanded to hit configured page targets.

---

## Testing

```bash
pip install pytest httpx
pytest
```

The suite (`tests/`) covers ingestion, the content engine, diagram formats,
proposal/case-study/knowledge/compliance/presentation/RFP generation, the agent
orchestrator (collaboration + review), all five exporters, semantic & graph
search, repository persistence/expansion, and the HTTP API end-to-end.

---

## Notes on scale & quality targets

The brief sets very large target volumes (5,000+ documents, 1,000+ case studies,
10,000+ reusable components). The platform is built to reach them through the
**continuous expansion** loop (`seed` / `expand`), which performs gap analysis
and generates additional artifacts until targets are met — bounded only by time
and (optionally) LLM cost. The repository tracks progress against each target
(visible in the **Expand** tab and `GET /api/stats`). For McKinsey/Accenture-grade
narrative prose at scale, configure an LLM provider; the same pipeline, agents,
reviewer and exporters are used in both modes.
