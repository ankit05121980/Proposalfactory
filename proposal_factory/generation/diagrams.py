"""Architecture diagram generation in PlantUML, Mermaid, Draw.io XML and SVG.

Every diagram is produced as editable source in the requested notation. The
factory knows how to render a small library of canonical enterprise diagrams
(business, application, data, cloud, infrastructure, network, security, AI) and
can emit any of them in any of the supported formats.
"""

from __future__ import annotations

from xml.sax.saxutils import escape

from ..models import Diagram, DiagramFormat

# Each diagram kind is described as a generic node/edge graph and rendered into
# the target notation. This keeps the four output formats consistent.

_LAYERS: dict[str, dict] = {
    "business": {
        "title": "Business Architecture",
        "nodes": ["Customers", "Channels", "Value Streams", "Capabilities", "Operating Model", "Partners"],
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)],
    },
    "application": {
        "title": "Application Architecture",
        "nodes": ["Web/Mobile", "API Gateway", "BFF", "Domain Services", "Event Bus", "Legacy Systems"],
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (3, 5)],
    },
    "data": {
        "title": "Data Architecture",
        "nodes": ["Sources", "Ingestion (CDC/Batch)", "Bronze", "Silver", "Gold", "Analytics & AI"],
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)],
    },
    "cloud": {
        "title": "Cloud Architecture",
        "nodes": ["Landing Zone", "Network Hub", "Workload Accounts", "Kubernetes", "Managed Data", "Observability"],
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (3, 5)],
    },
    "infrastructure": {
        "title": "Infrastructure Architecture",
        "nodes": ["Edge/CDN", "Load Balancer", "Compute (K8s)", "Storage", "Databases", "Backup/DR"],
        "edges": [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5)],
    },
    "network": {
        "title": "Network Architecture",
        "nodes": ["Internet", "WAF/DDoS", "Hub VPC", "Spoke VPCs", "Private Endpoints", "On-Prem (VPN/DX)"],
        "edges": [(0, 1), (1, 2), (2, 3), (3, 4), (2, 5)],
    },
    "security": {
        "title": "Security Architecture",
        "nodes": ["Identity (OIDC/SAML)", "Zero-Trust Gateway", "Policy Engine", "Secrets/KMS", "SIEM/SOAR", "Workloads"],
        "edges": [(0, 1), (1, 2), (2, 5), (3, 5), (5, 4)],
    },
    "ai": {
        "title": "AI Architecture",
        "nodes": ["Data Platform", "Feature Store", "Vector DB", "Model/LLM Gateway", "RAG Orchestrator", "Applications"],
        "edges": [(0, 1), (0, 2), (1, 3), (2, 4), (3, 4), (4, 5)],
    },
}


class DiagramFactory:
    def list_kinds(self) -> list[str]:
        return list(_LAYERS.keys())

    def build(self, kind: str, fmt: DiagramFormat, title: str | None = None) -> Diagram:
        spec = _LAYERS.get(kind, _LAYERS["application"])
        title = title or spec["title"]
        if fmt == DiagramFormat.PLANTUML:
            content = self._plantuml(spec, title)
        elif fmt == DiagramFormat.MERMAID:
            content = self._mermaid(spec)
        elif fmt == DiagramFormat.DRAWIO:
            content = self._drawio(spec, title)
        else:
            content = self._svg(spec, title)
        return Diagram(title=title, kind=kind, fmt=fmt, content=content)

    def build_all_formats(self, kind: str, title: str | None = None) -> list[Diagram]:
        return [self.build(kind, fmt, title) for fmt in DiagramFormat]

    # ------------------------------------------------------------------
    def _node_id(self, i: int) -> str:
        return f"n{i}"

    def _plantuml(self, spec: dict, title: str) -> str:
        lines = ["@startuml", f"title {title}", "skinparam componentStyle rectangle", ""]
        for i, name in enumerate(spec["nodes"]):
            lines.append(f'component "{name}" as {self._node_id(i)}')
        lines.append("")
        for a, b in spec["edges"]:
            lines.append(f"{self._node_id(a)} --> {self._node_id(b)}")
        lines.append("@enduml")
        return "\n".join(lines)

    def _mermaid(self, spec: dict) -> str:
        lines = ["flowchart LR"]
        for i, name in enumerate(spec["nodes"]):
            lines.append(f'    {self._node_id(i)}["{name}"]')
        for a, b in spec["edges"]:
            lines.append(f"    {self._node_id(a)} --> {self._node_id(b)}")
        return "\n".join(lines)

    def _drawio(self, spec: dict, title: str) -> str:
        cells = [
            '<mxCell id="0"/>',
            '<mxCell id="1" parent="0"/>',
        ]
        for i, name in enumerate(spec["nodes"]):
            x = 40 + (i % 3) * 220
            y = 40 + (i // 3) * 140
            cells.append(
                f'<mxCell id="{self._node_id(i)}" value="{escape(name)}" '
                f'style="rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;" '
                f'vertex="1" parent="1">'
                f'<mxGeometry x="{x}" y="{y}" width="180" height="60" as="geometry"/></mxCell>'
            )
        for k, (a, b) in enumerate(spec["edges"]):
            cells.append(
                f'<mxCell id="e{k}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;" '
                f'edge="1" parent="1" source="{self._node_id(a)}" target="{self._node_id(b)}">'
                f'<mxGeometry relative="1" as="geometry"/></mxCell>'
            )
        body = "".join(cells)
        return (
            '<mxfile host="proposal-factory">'
            f'<diagram name="{escape(title)}">'
            f"<mxGraphModel dx=\"800\" dy=\"600\" grid=\"1\" gridSize=\"10\" guides=\"1\" "
            f"tooltips=\"1\" connect=\"1\" arrows=\"1\" fold=\"1\" page=\"1\" pageScale=\"1\" "
            f"pageWidth=\"850\" pageHeight=\"1100\" math=\"0\" shadow=\"0\">"
            f"<root>{body}</root></mxGraphModel></diagram></mxfile>"
        )

    def _svg(self, spec: dict, title: str) -> str:
        nodes = spec["nodes"]
        cols = 3
        cell_w, cell_h, pad_x, pad_y, gap_x, gap_y = 180, 60, 30, 60, 40, 50
        rows = (len(nodes) + cols - 1) // cols
        width = pad_x * 2 + cols * cell_w + (cols - 1) * gap_x
        height = pad_y * 2 + rows * cell_h + (rows - 1) * gap_y
        positions = []
        for i in range(len(nodes)):
            r, c = divmod(i, cols)
            x = pad_x + c * (cell_w + gap_x)
            y = pad_y + r * (cell_h + gap_y)
            positions.append((x, y))
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Arial, sans-serif">',
            f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
            f'<text x="{width/2:.0f}" y="32" text-anchor="middle" font-size="20" '
            f'font-weight="bold" fill="#1f3b73">{escape(title)}</text>',
            '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" '
            'orient="auto" markerUnits="strokeWidth"><path d="M0,0 L8,3 L0,6 Z" fill="#6c8ebf"/></marker></defs>',
        ]
        for a, b in spec["edges"]:
            ax, ay = positions[a]
            bx, by = positions[b]
            parts.append(
                f'<line x1="{ax+cell_w/2:.0f}" y1="{ay+cell_h/2:.0f}" '
                f'x2="{bx+cell_w/2:.0f}" y2="{by+cell_h/2:.0f}" stroke="#6c8ebf" '
                f'stroke-width="2" marker-end="url(#arrow)"/>'
            )
        for i, name in enumerate(nodes):
            x, y = positions[i]
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" rx="8" '
                f'fill="#dae8fc" stroke="#6c8ebf" stroke-width="2"/>'
            )
            parts.append(
                f'<text x="{x+cell_w/2:.0f}" y="{y+cell_h/2+5:.0f}" text-anchor="middle" '
                f'font-size="13" fill="#102a54">{escape(name)}</text>'
            )
        parts.append("</svg>")
        return "\n".join(parts)


diagram_factory = DiagramFactory()
