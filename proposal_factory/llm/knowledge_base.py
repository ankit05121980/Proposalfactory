"""Curated enterprise knowledge base used by the offline content engine.

This module is intentionally data-rich: it encodes the domain facts, delivery
frameworks, technology stacks, KPIs, risks and consulting language that allow
the platform to assemble substantial, credible, enterprise-grade prose without
calling an external model.
"""

from __future__ import annotations

# --- Industry / domain knowledge ----------------------------------------------------

DOMAINS: dict[str, dict] = {
    "Banking": {
        "drivers": [
            "real-time payments and ISO 20022 migration",
            "open banking and embedded finance",
            "regulatory reporting and capital adequacy",
            "fraud and financial-crime prevention",
            "core banking modernization",
        ],
        "regulations": ["Basel III/IV", "PSD2", "SOX", "AML/KYC", "PCI-DSS", "GDPR"],
        "systems": ["core banking platform", "payments hub", "card management", "treasury", "AML engine"],
        "kpis": [
            ("Straight-through processing rate", "78%", "94%"),
            ("Payment settlement time", "T+1", "near real-time"),
            ("Fraud false-positive rate", "32%", "11%"),
            ("Cost-to-income ratio", "61%", "48%"),
        ],
        "stack": ["Java/Spring", "Kafka", "PostgreSQL", "Kubernetes", "Temenos/Mambu", "AWS/Azure"],
    },
    "Healthcare": {
        "drivers": [
            "interoperability via HL7 FHIR",
            "value-based care and population health",
            "clinical workflow digitization",
            "patient engagement and telehealth",
            "PHI protection and auditability",
        ],
        "regulations": ["HIPAA", "HITECH", "FDA 21 CFR Part 11", "GDPR"],
        "systems": ["EHR/EMR", "PACS", "HIE", "claims platform", "patient portal"],
        "kpis": [
            ("Average length of stay", "5.4 days", "4.1 days"),
            ("Claims first-pass acceptance", "82%", "96%"),
            ("Patient no-show rate", "18%", "7%"),
            ("Time to clinical insight", "hours", "minutes"),
        ],
        "stack": ["FHIR APIs", ".NET", "Snowflake", "Azure Health Data Services", "Kubernetes"],
    },
    "Government": {
        "drivers": [
            "citizen-centric digital services",
            "legacy mainframe modernization",
            "zero-trust security",
            "data sovereignty and transparency",
            "shared services consolidation",
        ],
        "regulations": ["FedRAMP", "NIST 800-53", "FISMA", "GDPR", "Section 508"],
        "systems": ["benefits platform", "identity service", "case management", "GIS", "tax system"],
        "kpis": [
            ("Digital service adoption", "34%", "71%"),
            ("Application processing time", "21 days", "3 days"),
            ("System availability", "99.0%", "99.95%"),
            ("Cost per transaction", "$14.20", "$3.80"),
        ],
        "stack": ["Java", "Angular", "PostgreSQL", "Kubernetes", "FedRAMP cloud", "Keycloak"],
    },
    "Telecom": {
        "drivers": [
            "5G monetization and network slicing",
            "OSS/BSS transformation",
            "customer experience and churn reduction",
            "edge computing",
            "network automation",
        ],
        "regulations": ["GDPR", "lawful intercept", "number portability", "SOC2"],
        "systems": ["BSS", "OSS", "CRM", "billing", "network inventory"],
        "kpis": [
            ("Customer churn", "2.4%/mo", "1.3%/mo"),
            ("Order-to-activation time", "72 hours", "4 hours"),
            ("ARPU", "$31", "$38"),
            ("Network incident MTTR", "94 min", "27 min"),
        ],
        "stack": ["Go", "Kafka", "Cassandra", "Kubernetes", "TM Forum Open APIs", "GCP/AWS"],
    },
    "Retail": {
        "drivers": [
            "unified commerce and omnichannel",
            "personalization and loyalty",
            "supply-chain visibility",
            "demand forecasting",
            "store-of-the-future",
        ],
        "regulations": ["PCI-DSS", "GDPR", "CCPA", "SOC2"],
        "systems": ["e-commerce", "OMS", "POS", "PIM", "WMS"],
        "kpis": [
            ("Conversion rate", "2.1%", "3.4%"),
            ("Cart abandonment", "71%", "58%"),
            ("Inventory accuracy", "86%", "98%"),
            ("Fulfilment cost per order", "$6.40", "$4.10"),
        ],
        "stack": ["Node.js", "React", "Kafka", "Elasticsearch", "commercetools", "AWS"],
    },
    "Insurance": {
        "drivers": [
            "claims automation and STP",
            "underwriting modernization",
            "usage-based and embedded insurance",
            "fraud analytics",
            "policy administration modernization",
        ],
        "regulations": ["Solvency II", "NAIC", "GDPR", "SOC2", "IFRS 17"],
        "systems": ["policy admin", "claims platform", "rating engine", "billing", "actuarial"],
        "kpis": [
            ("Claims cycle time", "11 days", "3 days"),
            ("Combined ratio", "103%", "96%"),
            ("Quote-to-bind conversion", "22%", "38%"),
            ("Straight-through claims", "31%", "67%"),
        ],
        "stack": ["Java", "Guidewire", "Python", "Databricks", "Kubernetes", "Azure"],
    },
    "Manufacturing": {
        "drivers": [
            "Industry 4.0 and smart factory",
            "predictive maintenance",
            "digital twin",
            "supply-chain resilience",
            "OT/IT convergence",
        ],
        "regulations": ["ISO 9001", "IEC 62443", "ITAR", "GDPR"],
        "systems": ["MES", "ERP", "SCADA", "PLM", "QMS"],
        "kpis": [
            ("Overall equipment effectiveness", "62%", "81%"),
            ("Unplanned downtime", "9.2%", "3.1%"),
            ("Scrap rate", "4.8%", "1.9%"),
            ("Forecast accuracy", "71%", "89%"),
        ],
        "stack": ["Python", "OPC-UA", "Kafka", "TimescaleDB", "Azure IoT", "Kubernetes"],
    },
    "Logistics": {
        "drivers": [
            "end-to-end shipment visibility",
            "route and network optimization",
            "warehouse automation",
            "control-tower analytics",
            "last-mile efficiency",
        ],
        "regulations": ["C-TPAT", "GDPR", "customs compliance", "SOC2"],
        "systems": ["TMS", "WMS", "yard management", "track-and-trace", "control tower"],
        "kpis": [
            ("On-time delivery", "88%", "97%"),
            ("Empty-mile percentage", "23%", "12%"),
            ("Warehouse throughput", "1.0x", "1.4x"),
            ("Freight cost per unit", "$2.30", "$1.70"),
        ],
        "stack": ["Go", "Kafka", "PostGIS", "Kubernetes", "OR-Tools", "AWS"],
    },
    "Energy": {
        "drivers": [
            "grid modernization and DER integration",
            "asset performance management",
            "energy trading and risk management",
            "decarbonization analytics",
            "smart metering",
        ],
        "regulations": ["NERC CIP", "ISO 50001", "GDPR", "SOC2"],
        "systems": ["SCADA", "ADMS", "ETRM", "AMI", "GIS"],
        "kpis": [
            ("Grid SAIDI", "112 min", "64 min"),
            ("Forecasting accuracy", "84%", "94%"),
            ("Asset utilization", "73%", "86%"),
            ("Carbon intensity", "0.42", "0.27"),
        ],
        "stack": ["Java", "Kafka", "TimescaleDB", "Kubernetes", "Azure", "Python"],
    },
    "Education": {
        "drivers": [
            "digital learning experience",
            "student success analytics",
            "administrative modernization",
            "research data platforms",
            "accessibility",
        ],
        "regulations": ["FERPA", "GDPR", "Section 508", "SOC2"],
        "systems": ["LMS", "SIS", "CRM", "research platform", "identity"],
        "kpis": [
            ("Retention rate", "78%", "87%"),
            ("Time-to-degree", "4.6 yrs", "4.1 yrs"),
            ("Support ticket resolution", "36 hours", "8 hours"),
            ("Course completion", "71%", "84%"),
        ],
        "stack": ["Ruby/Java", "React", "PostgreSQL", "Kubernetes", "AWS", "Snowflake"],
    },
    "General": {
        "drivers": [
            "digital transformation",
            "cloud modernization",
            "data-driven decision making",
            "operational efficiency",
            "customer experience improvement",
        ],
        "regulations": ["SOC2", "ISO 27001", "GDPR"],
        "systems": ["ERP", "CRM", "data platform", "integration layer", "identity"],
        "kpis": [
            ("Operating cost", "baseline", "-22%"),
            ("Time-to-market", "baseline", "-40%"),
            ("System availability", "99.5%", "99.95%"),
            ("Customer satisfaction (CSAT)", "76%", "89%"),
        ],
        "stack": ["Java/Python", "Kafka", "PostgreSQL", "Kubernetes", "AWS/Azure/GCP"],
    },
}

# --- Reusable technology & knowledge topics ----------------------------------------

KNOWLEDGE_TOPICS: dict[str, list[str]] = {
    "Cloud": [
        "Cloud Operating Model and Landing Zones",
        "Multi-Cloud and Hybrid Cloud Strategy",
        "Cloud Cost Optimization (FinOps)",
        "Cloud Migration Patterns (6 Rs)",
        "Kubernetes Platform Engineering",
        "Serverless Architecture Patterns",
        "Cloud Resilience and Disaster Recovery",
        "Well-Architected Reviews",
    ],
    "Data": [
        "Modern Data Platform Reference Architecture",
        "Data Mesh and Domain Ownership",
        "Lakehouse Architecture",
        "Data Governance and Catalog",
        "Master Data Management",
        "Real-Time Streaming Analytics",
        "Data Quality Frameworks",
        "Dimensional and Vault Modeling",
    ],
    "AI": [
        "Enterprise AI Operating Model",
        "Generative AI Reference Architecture",
        "Retrieval-Augmented Generation (RAG) Patterns",
        "MLOps and Model Lifecycle",
        "Responsible AI and Governance",
        "LLM Evaluation and Guardrails",
        "AI Agent Orchestration",
        "Feature Stores and Vector Databases",
    ],
    "Cybersecurity": [
        "Zero-Trust Architecture",
        "Identity and Access Management",
        "Cloud Security Posture Management",
        "Threat Modeling (STRIDE)",
        "DevSecOps and Supply-Chain Security",
        "Data Protection and Encryption",
        "Security Operations and SIEM/SOAR",
        "Incident Response Playbooks",
    ],
    "DevOps": [
        "CI/CD Pipeline Reference Design",
        "GitOps and Progressive Delivery",
        "Infrastructure as Code",
        "Observability (Logs, Metrics, Traces)",
        "Site Reliability Engineering",
        "Platform Engineering and Golden Paths",
        "Release Management and Feature Flags",
        "Chaos Engineering",
    ],
    "ERP": [
        "ERP Modernization Strategy",
        "S/4HANA Migration Patterns",
        "Clean Core and Extension Strategy",
        "Finance Transformation",
        "Supply Chain in ERP",
        "ERP Data Migration",
        "ERP Integration Architecture",
        "Change Management for ERP",
    ],
    "CRM": [
        "CRM Platform Strategy",
        "Customer 360 and CDP",
        "Sales and Service Cloud Patterns",
        "Marketing Automation",
        "CRM Data Quality",
        "CPQ and Revenue Operations",
        "Omnichannel Engagement",
        "CRM Analytics",
    ],
    "Application Modernization": [
        "Application Portfolio Assessment",
        "Strangler-Fig Decomposition",
        "Monolith-to-Microservices Patterns",
        "Domain-Driven Design",
        "API-Led Connectivity",
        "Event-Driven Architecture",
        "Containerization and Refactoring",
        "Technical Debt Reduction",
    ],
    "Digital Transformation": [
        "Digital Operating Model",
        "Customer Journey Transformation",
        "Product Operating Model",
        "Value Stream Mapping",
        "Agile at Scale (SAFe)",
        "Digital Maturity Assessment",
        "Business Capability Modeling",
        "Transformation Governance",
    ],
}

# --- Compliance frameworks ---------------------------------------------------------

COMPLIANCE_FRAMEWORKS: dict[str, dict] = {
    "SOC2": {
        "name": "SOC 2 (Trust Services Criteria)",
        "domains": ["Security", "Availability", "Processing Integrity", "Confidentiality", "Privacy"],
        "controls": [
            ("CC6.1", "Logical access controls restrict access to information assets."),
            ("CC6.6", "Encryption protects data at rest and in transit."),
            ("CC7.2", "Security monitoring detects anomalies and incidents."),
            ("CC7.3", "Incidents are evaluated and responded to."),
            ("A1.2", "Capacity is monitored to meet availability commitments."),
            ("C1.1", "Confidential information is identified and protected."),
        ],
    },
    "ISO27001": {
        "name": "ISO/IEC 27001:2022",
        "domains": ["Organizational", "People", "Physical", "Technological"],
        "controls": [
            ("A.5.15", "Access control policy is defined and enforced."),
            ("A.8.5", "Secure authentication mechanisms are implemented."),
            ("A.8.24", "Cryptography is used to protect information."),
            ("A.5.23", "Cloud service security is managed."),
            ("A.8.16", "Monitoring activities detect anomalous behaviour."),
            ("A.5.7", "Threat intelligence is collected and analysed."),
        ],
    },
    "HIPAA": {
        "name": "HIPAA Security & Privacy Rule",
        "domains": ["Administrative", "Physical", "Technical", "Privacy"],
        "controls": [
            ("164.308(a)(1)", "Security management process and risk analysis."),
            ("164.312(a)(1)", "Access control to ePHI."),
            ("164.312(e)(1)", "Transmission security for ePHI."),
            ("164.312(b)", "Audit controls record access to ePHI."),
            ("164.308(a)(5)", "Security awareness and training."),
            ("164.310(d)(1)", "Device and media controls."),
        ],
    },
    "PCI-DSS": {
        "name": "PCI-DSS v4.0",
        "domains": ["Network", "Cardholder Data", "Vulnerability", "Access", "Monitoring", "Policy"],
        "controls": [
            ("Req 1", "Install and maintain network security controls."),
            ("Req 3", "Protect stored account data."),
            ("Req 4", "Protect cardholder data with strong cryptography in transit."),
            ("Req 8", "Identify users and authenticate access."),
            ("Req 10", "Log and monitor all access to system components."),
            ("Req 11", "Test security of systems and networks regularly."),
        ],
    },
    "NIST": {
        "name": "NIST 800-53 Rev.5 / CSF 2.0",
        "domains": ["Identify", "Protect", "Detect", "Respond", "Recover", "Govern"],
        "controls": [
            ("AC-2", "Account management."),
            ("SC-13", "Cryptographic protection."),
            ("SI-4", "System monitoring."),
            ("IR-4", "Incident handling."),
            ("CP-9", "System backup."),
            ("RA-3", "Risk assessment."),
        ],
    },
    "FedRAMP": {
        "name": "FedRAMP (Moderate Baseline)",
        "domains": ["Access Control", "Audit", "Config Mgmt", "Contingency", "System Protection"],
        "controls": [
            ("AC-2", "Account management with least privilege."),
            ("AU-2", "Auditable events are defined and captured."),
            ("CM-6", "Configuration settings are baselined and enforced."),
            ("CP-9", "System backups are performed and tested."),
            ("SC-7", "Boundary protection is enforced."),
            ("IA-2", "Multi-factor authentication for all users."),
        ],
    },
    "GDPR": {
        "name": "EU GDPR",
        "domains": ["Lawfulness", "Data Subject Rights", "Security", "Accountability", "Transfers"],
        "controls": [
            ("Art. 5", "Principles of processing personal data."),
            ("Art. 25", "Data protection by design and by default."),
            ("Art. 30", "Records of processing activities."),
            ("Art. 32", "Security of processing."),
            ("Art. 33", "Breach notification within 72 hours."),
            ("Art. 35", "Data protection impact assessment."),
        ],
    },
}

# --- Consulting language fragments -------------------------------------------------

VALUE_PHRASES = [
    "measurable business value",
    "durable competitive advantage",
    "operational resilience",
    "accelerated time-to-value",
    "structural cost reduction",
    "improved customer experience",
    "regulatory confidence",
    "data-driven decision making",
]

QUALITIES = [
    "scalable",
    "secure",
    "resilient",
    "cost-efficient",
    "observable",
    "compliant",
    "future-proof",
    "vendor-neutral",
]

DELIVERY_PRINCIPLES = [
    "agile, outcome-based delivery with two-week sprints and demonstrable increments",
    "a thin-slice, risk-first sequencing that proves the architecture early",
    "automation-first engineering with CI/CD, IaC and policy-as-code",
    "embedded security and compliance from day one (shift-left)",
    "co-located product, engineering and SRE squads aligned to value streams",
    "fact-based governance with transparent metrics and decision logs",
]

RISKS = [
    ("Scope ambiguity in legacy interfaces", "High", "Medium", "Run a discovery spike and freeze interface contracts before build."),
    ("Data quality below expectation", "High", "High", "Establish data profiling and a remediation backlog in mobilization."),
    ("Key-person dependency on legacy SMEs", "Medium", "High", "Pair-program and capture knowledge in living documentation."),
    ("Regulatory change during delivery", "Medium", "Medium", "Maintain a compliance watch and modular control design."),
    ("Integration latency with third parties", "Medium", "Medium", "Introduce async patterns, caching and circuit breakers."),
    ("Adoption resistance from end users", "Medium", "High", "Invest in change management, champions and phased rollout."),
    ("Cloud cost overrun", "Low", "Medium", "Apply FinOps guardrails, budgets and rightsizing automation."),
    ("Performance under peak load", "Medium", "High", "Define NFRs and run load tests against production-like data."),
]

ASSUMPTIONS = [
    "Client SMEs are available for workshops at the agreed cadence.",
    "Non-production environments mirror production topology.",
    "Required third-party licenses and API credentials are provisioned by the client.",
    "Source-system documentation and data dictionaries are made available.",
    "Decisions are made within two business days of escalation.",
    "The client provides timely access to security and compliance stakeholders.",
    "Existing CI/CD tooling can be extended for the new workloads.",
]

DEPENDENCIES = [
    "Provisioning of cloud landing zones and network connectivity.",
    "Completion of identity-provider integration (SSO/SAML/OIDC).",
    "Availability of test data and data-sharing agreements.",
    "Sign-off of non-functional requirements and SLAs.",
    "Third-party vendor readiness for integration testing.",
    "Security control inheritance from the enterprise platform team.",
]


def domain_data(name: str) -> dict:
    return DOMAINS.get(name, DOMAINS["General"])
