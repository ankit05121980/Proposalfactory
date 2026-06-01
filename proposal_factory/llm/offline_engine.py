"""Deterministic offline content engine.

Given a context describing *what* needs to be written (section kind, domain,
client, target length), the engine assembles real, structured, enterprise-grade
markdown prose from the curated knowledge base. Output is deterministic for a
given context (seeded RNG) yet varied across sections, which keeps generated
documents coherent and reproducible without any external dependency.
"""

from __future__ import annotations

import hashlib
import random
import textwrap

from ..config import Settings
from . import knowledge_base as kb


class OfflineEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    # ------------------------------------------------------------------
    def generate(self, prompt: str, context: dict | None = None) -> str:
        context = context or {}
        seed_src = f"{context.get('heading','')}|{context.get('kind','')}|{context.get('domain','')}|{prompt[:80]}"
        rng = random.Random(int(hashlib.sha256(seed_src.encode()).hexdigest(), 16) % (2**32))

        kind = context.get("kind", "generic")
        target_words = int(context.get("target_words", 350))
        method = getattr(self, f"_gen_{kind}", None)
        if method is None:
            text = self._gen_generic(rng, context)
        else:
            text = method(rng, context)
        return self._pad(text, target_words, rng, context)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _domain(self, context: dict) -> dict:
        return kb.domain_data(context.get("domain", "General"))

    def _client(self, context: dict) -> str:
        return context.get("client", "the client")

    def _para(self, rng: random.Random, sentences: list[str]) -> str:
        return " ".join(s for s in sentences if s)

    def _pad(self, text: str, target_words: int, rng: random.Random, context: dict) -> str:
        """Extend ``text`` with relevant elaboration until it nears ``target_words``."""

        words = len(text.split())
        guard = 0
        while words < target_words and guard < 60:
            guard += 1
            text += "\n\n" + self._elaboration(rng, context, guard)
            words = len(text.split())
        return text.strip()

    def _elaboration(self, rng: random.Random, context: dict, n: int) -> str:
        d = self._domain(context)
        client = self._client(context)
        driver = rng.choice(d["drivers"])
        quality = rng.choice(kb.QUALITIES)
        value = rng.choice(kb.VALUE_PHRASES)
        principle = rng.choice(kb.DELIVERY_PRINCIPLES)
        stack = ", ".join(rng.sample(d["stack"], min(3, len(d["stack"]))))
        topics = [
            f"In the context of {driver}, the proposed approach prioritises a {quality} "
            f"foundation that compounds into {value}. We sequence work so that the highest-risk "
            f"assumptions are validated first, de-risking subsequent investment for {client}.",
            f"Operationally, delivery is anchored in {principle}. This ensures that every "
            f"increment is independently demonstrable, measurable against agreed outcomes, and "
            f"production-ready rather than a throw-away prototype.",
            f"From a technology standpoint, the reference implementation leverages {stack}, "
            f"selected for portability, an active ecosystem and alignment with {client}'s existing "
            f"engineering capabilities to minimise lock-in and reskilling cost.",
            f"We embed {rng.choice(d['regulations'])} and {rng.choice(d['regulations'])} "
            f"requirements directly into the design, treating compliance as an architectural "
            f"property rather than a downstream audit activity.",
            f"Benchmarked against leading practice, comparable programmes have shifted "
            f"{rng.choice(d['kpis'])[0].lower()} from baseline to a top-quartile position within "
            f"two to three delivery increments when this pattern is applied consistently.",
        ]
        return self._para(rng, [rng.choice(topics)])

    # ------------------------------------------------------------------
    # Section generators
    # ------------------------------------------------------------------
    def _gen_executive_summary(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        client = self._client(context)
        engagement = context.get("engagement", "this engagement")
        kpi = rng.choice(d["kpis"])
        return self._para(
            rng,
            [
                f"## Executive Summary",
                f"\n{client} is pursuing {engagement} to address {rng.choice(d['drivers'])} "
                f"while building a {rng.choice(kb.QUALITIES)} and {rng.choice(kb.QUALITIES)} "
                f"foundation for growth. This proposal sets out a pragmatic, outcome-based plan "
                f"that delivers {rng.choice(kb.VALUE_PHRASES)} early and compounds it across the "
                f"programme.",
                f"\nOur solution combines a modern target architecture, an automation-first "
                f"engineering model, and embedded security and compliance. We anchor success in "
                f"measurable outcomes: for example, moving **{kpi[0]}** from *{kpi[1]}* toward "
                f"*{kpi[2]}* within the first phases of delivery.",
                f"\nThe engagement is structured into mobilization, foundation, scaled delivery, "
                f"and run phases. Each phase produces working software, validated architecture, "
                f"and a defensible evidence trail for {', '.join(d['regulations'][:3])}.",
                f"\nWe bring proven accelerators, reference architectures, and a senior team that "
                f"has delivered comparable transformations in {context.get('domain','the sector')}. "
                f"The result is reduced delivery risk and a clear path to {rng.choice(kb.VALUE_PHRASES)}.",
            ],
        )

    def _gen_understanding(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        client = self._client(context)
        reqs = context.get("requirements") or []
        bullets = "\n".join(f"- {r}" for r in reqs[:8])
        body = (
            f"## Understanding of Requirements\n\n"
            f"We understand that {client} must address {rng.choice(d['drivers'])} and "
            f"{rng.choice(d['drivers'])} against a backdrop of {rng.choice(d['regulations'])} "
            f"obligations and rising stakeholder expectations. The current landscape spans "
            f"{', '.join(d['systems'][:4])}, which constrains agility and increases total cost "
            f"of ownership.\n\n"
        )
        if bullets:
            body += "The key requirements we have extracted from the provided documents are:\n\n" + bullets + "\n\n"
        body += (
            "We have grouped these requirements into functional capabilities, non-functional "
            "requirements (security, performance, availability, scalability), and compliance "
            "obligations. This taxonomy drives traceability from requirement to design decision "
            "to test case, ensuring nothing is lost between intent and implementation."
        )
        return body

    def _gen_current_state(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        return (
            f"## Current State Assessment\n\n"
            f"The current estate is characterised by {', '.join(d['systems'][:4])} that have "
            f"evolved organically. While functional, these systems exhibit tight coupling, "
            f"point-to-point integration, limited observability, and accumulated technical debt. "
            f"Manual processes persist in key journeys, constraining {rng.choice(d['kpis'])[0].lower()} "
            f"and elevating operational risk.\n\n"
            f"Our assessment evaluates the estate across six dimensions: business capability "
            f"coverage, application health, data quality, integration patterns, security posture, "
            f"and operational maturity. Each dimension is scored to produce a heat-map that "
            f"prioritises remediation by value and risk.\n\n"
            f"| Dimension | Maturity | Primary Gap |\n|---|---|---|\n"
            f"| Business capability | Developing | Fragmented ownership |\n"
            f"| Application health | Constrained | Monolithic coupling |\n"
            f"| Data quality | Variable | No single source of truth |\n"
            f"| Integration | Point-to-point | Brittle, synchronous |\n"
            f"| Security | Reactive | Perimeter-centric |\n"
            f"| Operations | Manual | Limited observability |\n"
        )

    def _gen_future_state(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        client = self._client(context)
        return (
            f"## Future State Vision\n\n"
            f"The target state positions {client} as a {rng.choice(kb.QUALITIES)}, "
            f"{rng.choice(kb.QUALITIES)} and data-driven organisation. Business capabilities are "
            f"realised through loosely-coupled, independently deployable services exposed via "
            f"well-governed APIs and events. A unified data platform provides a trusted source of "
            f"truth that powers analytics and AI.\n\n"
            f"This future state directly enables {rng.choice(d['drivers'])} and "
            f"{rng.choice(d['drivers'])}, while institutionalising security and compliance as "
            f"architectural properties. The operating model shifts from project to product, with "
            f"long-lived teams aligned to value streams and accountable for outcomes."
        )

    def _gen_solution_approach(self, rng: random.Random, context: dict) -> str:
        principle1, principle2 = rng.sample(kb.DELIVERY_PRINCIPLES, 2)
        return (
            f"## Solution Approach\n\n"
            f"Our approach is grounded in {principle1}, complemented by {principle2}. We begin "
            f"with a focused discovery and mobilization phase that confirms scope, establishes the "
            f"delivery platform, and validates the riskiest architectural assumptions through a "
            f"thin end-to-end slice.\n\n"
            f"We then scale delivery across value streams, using reference architectures and "
            f"accelerators to maintain velocity without sacrificing quality. Continuous review by "
            f"our AI Architect Reviewer and senior practitioners ensures designs remain "
            f"{rng.choice(kb.QUALITIES)} and aligned to leading practice.\n\n"
            f"Throughout, we operate transparent, fact-based governance: a live backlog, "
            f"decision log, risk register, and a metrics dashboard that ties engineering activity "
            f"to business outcomes."
        )

    def _gen_technical_architecture(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        stack = ", ".join(d["stack"])
        return (
            f"## Technical Architecture\n\n"
            f"The technical architecture follows a cloud-native, event-driven, microservices "
            f"pattern. Services are containerised and orchestrated on Kubernetes, communicate "
            f"through a combination of synchronous APIs (REST/gRPC) and asynchronous events "
            f"(Kafka), and are fronted by an API gateway enforcing authentication, rate limiting "
            f"and observability.\n\n"
            f"The reference technology stack comprises {stack}. Cross-cutting concerns — "
            f"identity, secrets, configuration, logging, metrics and tracing — are provided as "
            f"platform capabilities so that product teams focus on business logic.\n\n"
            f"Non-functional requirements are first-class: the design targets 99.95% availability "
            f"through multi-AZ deployment, horizontal autoscaling, graceful degradation via "
            f"circuit breakers, and automated failover. Performance budgets and SLOs are defined "
            f"per service and enforced in CI."
        )

    def _gen_application_architecture(self, rng: random.Random, context: dict) -> str:
        return (
            "## Application Architecture\n\n"
            "Applications are decomposed using Domain-Driven Design into bounded contexts that map "
            "to business capabilities. Each context owns its data and exposes capabilities via "
            "versioned APIs and domain events, eliminating the brittle point-to-point integration "
            "of the current estate.\n\n"
            "A backend-for-frontend layer tailors APIs to channel needs (web, mobile, partner). "
            "Shared concerns such as authentication, feature flags and audit are provided by the "
            "platform. The strangler-fig pattern incrementally retires legacy components without a "
            "high-risk big-bang cutover."
        )

    def _gen_data_architecture(self, rng: random.Random, context: dict) -> str:
        return (
            "## Data Architecture\n\n"
            "The data architecture adopts a lakehouse pattern with clearly delineated bronze "
            "(raw), silver (conformed) and gold (curated) zones. Streaming ingestion captures "
            "change-data-capture events in near real time, while batch pipelines consolidate "
            "historical and third-party data.\n\n"
            "Data products are owned by domains under a data-mesh operating model, governed by a "
            "central catalog with lineage, quality rules and access policies. A semantic layer "
            "provides consistent metrics, and a feature store plus vector database serve analytics "
            "and AI workloads. Personally identifiable and regulated data are tokenised, encrypted "
            "and access-controlled end to end."
        )

    def _gen_security_architecture(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        return (
            f"## Security Architecture\n\n"
            f"Security follows zero-trust principles: never trust, always verify. Every request is "
            f"authenticated and authorised, network segmentation is enforced via micro-perimeters, "
            f"and least-privilege access is granted just-in-time. Identity is federated through "
            f"OIDC/SAML with mandatory multi-factor authentication.\n\n"
            f"Data is encrypted at rest (AES-256) and in transit (TLS 1.3), with keys managed in a "
            f"dedicated KMS/HSM and rotated automatically. Secrets are never stored in code. A "
            f"DevSecOps pipeline performs SAST, DAST, SCA and IaC scanning, while runtime "
            f"protection, SIEM/SOAR and continuous posture management provide detection and "
            f"response. Controls are mapped to {', '.join(d['regulations'][:3])} for auditable "
            f"compliance."
        )

    def _gen_integration_architecture(self, rng: random.Random, context: dict) -> str:
        return (
            "## Integration Architecture\n\n"
            "Integration follows an API-led, event-first model. System APIs encapsulate systems of "
            "record, process APIs orchestrate business logic, and experience APIs serve channels. "
            "An event backbone (Kafka) enables loose coupling, replayability and real-time "
            "propagation of state changes.\n\n"
            "Resilience patterns — retries with backoff, idempotency keys, circuit breakers, "
            "dead-letter queues and the saga pattern for distributed transactions — ensure the "
            "integration fabric degrades gracefully. All interfaces are contract-tested and "
            "versioned to allow independent evolution."
        )

    def _gen_cloud_architecture(self, rng: random.Random, context: dict) -> str:
        return (
            "## Cloud Architecture\n\n"
            "The cloud foundation is established as a well-architected landing zone with a "
            "multi-account/subscription structure separating management, security, shared services "
            "and workload environments. Network topology uses hub-and-spoke with private "
            "connectivity, egress control and DDoS protection.\n\n"
            "Infrastructure is defined as code (Terraform) and deployed through GitOps. FinOps "
            "guardrails — budgets, tagging, rightsizing and anomaly detection — keep spend "
            "predictable. Workloads are designed for portability across providers to avoid "
            "lock-in, and resilience is achieved through multi-AZ deployment with tested "
            "disaster-recovery runbooks targeting defined RTO/RPO."
        )

    def _gen_roadmap(self, rng: random.Random, context: dict) -> str:
        return (
            "## Implementation Roadmap\n\n"
            "Delivery is organised into four phases that progressively de-risk and scale the "
            "programme:\n\n"
            "1. **Mobilize (Phase 0)** — establish teams, delivery platform, landing zone and a "
            "thin end-to-end slice that proves the architecture.\n"
            "2. **Foundation (Phase 1)** — build shared platform capabilities, core data products "
            "and the first production-grade business capability.\n"
            "3. **Scale (Phase 2)** — deliver value streams in parallel, migrate workloads using "
            "the strangler-fig pattern, and decommission legacy components.\n"
            "4. **Optimize & Run (Phase 3)** — harden operations, tune performance and cost, and "
            "transition to a product operating model.\n\n"
            "Each phase has explicit entry/exit criteria, demonstrable outcomes and a go/no-go "
            "review, allowing investment to be staged against proven value."
        )

    def _gen_project_plan(self, rng: random.Random, context: dict) -> str:
        return (
            "## Project Plan\n\n"
            "The plan is delivered through cross-functional squads operating on a two-week sprint "
            "cadence, synchronised by a programme-level increment review. Work is tracked in a "
            "single backlog with clear definitions of ready and done.\n\n"
            "| Workstream | Phase 0 | Phase 1 | Phase 2 | Phase 3 |\n|---|---|---|---|---|\n"
            "| Platform & Cloud | Landing zone | Shared services | Scale & harden | Optimize |\n"
            "| Data | Profiling | Core products | Domain products | Governance |\n"
            "| Applications | Thin slice | First capability | Value streams | Decommission |\n"
            "| Security | Baseline | Controls | Continuous | Assurance |\n"
            "| Change & Ops | Mobilize | Enablement | Adoption | Run model |\n\n"
            "Critical path, dependencies and milestones are managed transparently, with weekly "
            "burn-up reporting against committed outcomes."
        )

    def _gen_migration(self, rng: random.Random, context: dict) -> str:
        return (
            "## Migration Strategy\n\n"
            "Migration applies the 6 Rs framework (rehost, replatform, refactor, repurchase, "
            "retire, retain) to each application and dataset, guided by a portfolio assessment "
            "that scores business value, technical fit and risk. The strangler-fig pattern routes "
            "traffic incrementally from legacy to new components behind a facade, enabling "
            "reversible, low-risk cutover.\n\n"
            "Data migration follows extract-transform-validate-load with reconciliation at each "
            "stage, dual-running where required, and a tested rollback plan. Cutover is rehearsed "
            "in non-production using production-like data before any go-live."
        )

    def _gen_testing(self, rng: random.Random, context: dict) -> str:
        return (
            "## Testing Strategy\n\n"
            "Quality is engineered in, not inspected at the end. The strategy follows the test "
            "pyramid: a broad base of fast unit tests, a layer of integration and contract tests, "
            "and a focused set of end-to-end and exploratory tests. Test automation is embedded in "
            "CI/CD so every change is validated before promotion.\n\n"
            "Non-functional testing covers performance and load (against production-like data), "
            "security (SAST/DAST/penetration), resilience (chaos experiments), and accessibility. "
            "Test data is synthetic or masked to protect regulated information. Quality gates "
            "enforce coverage, complexity and vulnerability thresholds."
        )

    def _gen_support_model(self, rng: random.Random, context: dict) -> str:
        return (
            "## Support Model\n\n"
            "Operations follow Site Reliability Engineering practice with clear SLOs, error "
            "budgets and on-call rotations. A three-tier support model (L1 service desk, L2 "
            "application support, L3 engineering) is underpinned by full-stack observability — "
            "logs, metrics and distributed traces — and automated alerting on symptoms, not just "
            "causes.\n\n"
            "Runbooks and automated remediation reduce mean-time-to-recovery, while blameless "
            "post-incident reviews drive continuous improvement. A clear hypercare-to-steady-state "
            "transition plan ensures sustainable operations after go-live."
        )

    def _gen_risk_register(self, rng: random.Random, context: dict) -> str:
        rows = "\n".join(
            f"| R{i+1} | {r[0]} | {r[1]} | {r[2]} | {r[3]} |"
            for i, r in enumerate(kb.RISKS)
        )
        return (
            "## Risk Register\n\n"
            "Risks are managed actively through a living register reviewed each sprint. Each risk "
            "carries an owner, likelihood, impact and mitigation, with escalation thresholds.\n\n"
            "| ID | Risk | Likelihood | Impact | Mitigation |\n|---|---|---|---|---|\n"
            + rows
        )

    def _gen_assumptions(self, rng: random.Random, context: dict) -> str:
        items = "\n".join(f"- {a}" for a in kb.ASSUMPTIONS)
        return "## Assumptions\n\nThe proposal is based on the following assumptions, to be confirmed during mobilization:\n\n" + items

    def _gen_dependencies(self, rng: random.Random, context: dict) -> str:
        items = "\n".join(f"- {a}" for a in kb.DEPENDENCIES)
        return "## Dependencies\n\nSuccessful delivery depends on the timely resolution of the following dependencies:\n\n" + items

    def _gen_commercial(self, rng: random.Random, context: dict) -> str:
        return (
            "## Commercial Inputs\n\n"
            "We propose an outcome-aligned commercial model that balances predictability with "
            "flexibility. Mobilization and foundation are delivered as fixed-scope, fixed-price "
            "increments; scaled delivery uses a capacity-based model with outcome-linked "
            "incentives.\n\n"
            "| Phase | Commercial Model | Basis |\n|---|---|---|\n"
            "| Mobilize | Fixed price | Defined scope |\n"
            "| Foundation | Fixed price | Reference architecture |\n"
            "| Scale | Capacity + outcomes | Value-stream squads |\n"
            "| Run | Managed service | SLA-based |\n\n"
            "Detailed pricing, rate cards and assumptions are provided under separate commercial "
            "cover and are subject to final scope confirmation."
        )

    def _gen_compliance_matrix(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        regs = d["regulations"][:4]
        rows = "\n".join(
            f"| {r} | Addressed | Controls embedded in architecture and pipeline | Design docs, scan reports, audit logs |"
            for r in regs
        )
        return (
            "## Compliance Matrix\n\n"
            "The following matrix maps applicable obligations to our response and the evidence we "
            "produce:\n\n"
            "| Obligation | Status | Response | Evidence |\n|---|---|---|---|\n" + rows
        )

    def _gen_case_study_challenge(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        client = self._client(context)
        return (
            f"## Client Challenge\n\n"
            f"{client} faced mounting pressure from {rng.choice(d['drivers'])} while operating "
            f"{', '.join(d['systems'][:3])} that could no longer keep pace. Symptoms included "
            f"stagnating {rng.choice(d['kpis'])[0].lower()}, rising operating cost, and growing "
            f"exposure to {rng.choice(d['regulations'])} obligations.\n\n"
            f"Leadership set an ambitious goal: transform the core platform without disrupting "
            f"day-to-day operations, and demonstrate value within the first two quarters."
        )

    def _gen_case_study_outcomes(self, rng: random.Random, context: dict) -> str:
        d = self._domain(context)
        kpis = rng.sample(d["kpis"], min(4, len(d["kpis"])))
        rows = "\n".join(f"| {k[0]} | {k[1]} | {k[2]} |" for k in kpis)
        return (
            "## Business Outcomes & KPIs\n\n"
            "The programme delivered measurable, audited improvements across the metrics that "
            "mattered most to the business:\n\n"
            "| KPI | Before | After |\n|---|---|---|\n" + rows + "\n\n"
            "Beyond the headline metrics, the engagement established a durable platform and "
            "operating model that continues to compound value quarter over quarter."
        )

    def _gen_lessons(self, rng: random.Random, context: dict) -> str:
        return (
            "## Lessons Learned\n\n"
            "- Proving the architecture with a thin end-to-end slice early eliminated the largest "
            "delivery risks.\n"
            "- Investing in data quality up front prevented costly rework downstream.\n"
            "- Treating security and compliance as architectural properties avoided late-stage "
            "surprises.\n"
            "- Co-located product and engineering squads dramatically improved decision velocity.\n"
            "- Transparent, outcome-based metrics sustained executive sponsorship throughout."
        )

    def _gen_knowledge_article(self, rng: random.Random, context: dict) -> str:
        topic = context.get("topic", context.get("heading", "Enterprise Architecture"))
        return (
            f"## {topic}\n\n"
            f"This article provides a practitioner's reference for **{topic}**, covering the "
            f"problem it solves, a reference design, implementation guidance, anti-patterns, and "
            f"the metrics that signal success.\n\n"
            f"### Why it matters\n\n"
            f"Organisations adopting {topic.lower()} pursue {rng.choice(kb.VALUE_PHRASES)} and "
            f"{rng.choice(kb.VALUE_PHRASES)}. Done well, it yields a {rng.choice(kb.QUALITIES)}, "
            f"{rng.choice(kb.QUALITIES)} capability; done poorly, it introduces accidental "
            f"complexity and operational drag.\n\n"
            f"### Reference design\n\n"
            f"The recommended design separates concerns into clearly bounded layers, favours "
            f"declarative configuration, and automates the path from commit to production. "
            f"Standard interfaces and golden paths reduce cognitive load and enforce consistency.\n\n"
            f"### Implementation guidance\n\n"
            f"Start small with a measurable pilot, codify the pattern as a reusable template, then "
            f"scale through enablement and platform support. Instrument everything so improvement "
            f"is evidence-based.\n\n"
            f"### Anti-patterns to avoid\n\n"
            f"- Big-bang adoption without a reversible path.\n"
            f"- Treating the capability as a one-off project rather than a product.\n"
            f"- Ignoring observability and cost from the outset."
        )

    def _gen_generic(self, rng: random.Random, context: dict) -> str:
        heading = context.get("heading", "Section")
        d = self._domain(context)
        client = self._client(context)
        return (
            f"## {heading}\n\n"
            f"This section addresses **{heading}** for {client}. We approach it with the same "
            f"rigour applied across the engagement: grounded in {rng.choice(d['drivers'])}, "
            f"aligned to {rng.choice(d['regulations'])} obligations, and engineered to be "
            f"{rng.choice(kb.QUALITIES)} and {rng.choice(kb.QUALITIES)}.\n\n"
            f"Our recommendation balances near-term outcomes with long-term architectural "
            f"integrity, ensuring that decisions made here reinforce rather than constrain the "
            f"broader target state and deliver {rng.choice(kb.VALUE_PHRASES)}."
        )


def wrap(text: str, width: int = 100) -> str:
    return "\n".join(textwrap.fill(line, width) if line.strip() else line for line in text.splitlines())
