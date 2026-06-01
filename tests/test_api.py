from fastapi.testclient import TestClient

from proposal_factory.api import create_app


def _client():
    return TestClient(create_app())


def test_health_offline_mode():
    c = _client()
    r = c.get("/api/health")
    assert r.status_code == 200
    assert r.json()["mode"] == "offline-engine"


def test_index_page_served():
    c = _client()
    r = c.get("/")
    assert r.status_code == 200
    assert "Proposal Factory" in r.text


def test_agents_endpoint():
    c = _client()
    r = c.get("/api/agents")
    names = [a["name"] for a in r.json()["agents"]]
    assert "Proposal Agent" in names
    assert "Reviewer Agent" in names
    assert len(names) == 9


def test_generate_and_export_flow():
    c = _client()
    payload = {
        "client_name": "TestCo",
        "engagement_name": "Cloud Migration",
        "domain": "Retail",
        "target_pages": 12,
        "include": ["Proposal"],
        "documents": [{"filename": "rfp.txt", "text": "The platform shall support omnichannel commerce."}],
    }
    r = c.post("/api/generate", json=payload)
    assert r.status_code == 200
    arts = r.json()["artifacts"]
    assert arts
    aid = arts[0]["id"]

    # view
    assert c.get(f"/api/artifacts/{aid}/view").status_code == 200
    # export each format
    for fmt in ("md", "html", "docx", "pdf", "pptx"):
        resp = c.get(f"/api/artifacts/{aid}/export/{fmt}")
        assert resp.status_code == 200
        assert len(resp.content) > 200


def test_search_endpoint():
    c = _client()
    c.post("/api/generate", json={"domain": "Banking", "target_pages": 10, "include": ["Proposal"]})
    r = c.get("/api/search", params={"q": "security architecture", "top_k": 5})
    assert r.status_code == 200
    assert "results" in r.json()


def test_expand_endpoint():
    c = _client()
    r = c.post("/api/expand", json={"max_new": 8})
    assert r.status_code == 200
    assert r.json()["produced"] == 8
