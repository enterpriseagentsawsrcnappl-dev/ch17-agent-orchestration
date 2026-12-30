from fastapi.testclient import TestClient

from tests.unit.conftest import ACCOUNT, APPROVER, NO_EVIDENCE_QUESTION, OTHER_ACCOUNT, PLATFORM, QUESTION

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def _start(client, template="knowledge-qa", framework="langgraph", **extra):
    body = {"template": template, "question": QUESTION, "framework": framework, **extra}
    return client.post("/v1/runs", json=body, headers=ACCOUNT)


def test_health_endpoints_report_ok(client):
    assert client.get("/health/live").json() == {"status": "ok"}
    ready = client.get("/health/ready").json()
    assert ready["status"] == "ok"


def test_swagger_and_openapi_are_served(client):
    assert client.get("/docs").status_code == 200
    assert "paths" in client.get("/openapi.json").json()


def test_every_route_has_summary_tags_and_typed_responses(client):
    spec = client.get("/openapi.json").json()
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            if method not in HTTP_METHODS:
                continue
            assert op.get("summary"), f"{method} {path} has no summary"
            assert op.get("tags"), f"{method} {path} has no tags"
            assert "200" in op["responses"] or "201" in op["responses"], f"{method} {path} has no success schema"


def test_missing_account_header_returns_401_envelope(client):
    resp = client.post("/v1/runs", json={"template": "knowledge-qa", "question": QUESTION})
    assert resp.status_code == 401
    assert resp.json()["code"] == "unauthenticated"


def test_start_run_returns_201_with_cited_answer(client):
    resp = _start(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "succeeded"
    assert body["output"]["status"] == "answered"
    assert body["output"]["citations"][0]["doc_id"] == "doc-001"
    assert body["trace"] == ["retrieve", "reason", "answer"]


def test_gated_run_waits_and_an_approver_resumes_it(client):
    run = _start(client, template="research-cited").json()
    assert run["status"] == "waiting_approval"
    assert run["output"] is None
    decided = client.post(f"/v1/approvals/{run['approval_id']}/decision",
                          json={"decision": "approve", "reason": "Checked"}, headers=APPROVER)
    assert decided.status_code == 200
    body = decided.json()
    assert body["approval"]["status"] == "approved"
    assert body["run"]["status"] == "succeeded"
    assert body["run"]["output"]["answer"]


def test_decision_requires_the_approver_role(client):
    run = _start(client, template="research-cited").json()
    resp = client.post(f"/v1/approvals/{run['approval_id']}/decision", json={"decision": "approve"}, headers=ACCOUNT)
    assert resp.status_code == 403
    assert resp.json()["code"] == "forbidden"


def test_decision_with_bad_value_is_a_validation_error(client):
    run = _start(client, template="research-cited").json()
    resp = client.post(f"/v1/approvals/{run['approval_id']}/decision", json={"decision": "maybe"}, headers=APPROVER)
    assert resp.status_code == 422
    assert resp.json()["code"] == "validation_error"


def test_decision_on_unknown_approval_is_404(client):
    resp = client.post("/v1/approvals/apr-missing/decision", json={"decision": "approve"}, headers=APPROVER)
    assert resp.status_code == 404
    assert resp.json()["code"] == "APPROVAL_NOT_FOUND"


def test_unknown_template_is_404(client):
    resp = _start(client, template="no-such-template")
    assert resp.status_code == 404
    assert resp.json()["code"] == "TEMPLATE_NOT_FOUND"


def test_empty_question_is_a_validation_error_envelope(client):
    resp = client.post("/v1/runs", json={"template": "knowledge-qa", "question": ""}, headers=ACCOUNT)
    assert resp.status_code == 422
    body = resp.json()
    assert body["code"] == "validation_error"
    assert "question" in body["message"]


def test_run_is_hidden_from_other_accounts(client):
    run = _start(client).json()
    assert client.get(f"/v1/runs/{run['id']}", headers=OTHER_ACCOUNT).status_code == 404
    assert client.get(f"/v1/runs/{run['id']}", headers=ACCOUNT).status_code == 200


def test_failed_run_can_be_resumed_and_succeeded_run_cannot(client):
    failed = _start(client, simulate_failure="retrieve").json()
    assert failed["status"] == "failed"
    assert failed["error"]["code"] == "NODE_FAILED"
    resumed = client.post(f"/v1/runs/{failed['id']}/resume", headers=ACCOUNT)
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "succeeded"
    again = client.post(f"/v1/runs/{failed['id']}/resume", headers=ACCOUNT)
    assert again.status_code == 409
    assert again.json()["code"] == "RUN_NOT_FAILED"


def test_strands_framework_runs_through_the_api(client):
    resp = _start(client, framework="strands")
    assert resp.status_code == 201
    assert resp.json()["framework"] == "strands"
    assert resp.json()["output"]["status"] == "answered"


def test_no_evidence_question_is_answered_with_none_found(client):
    body = client.post("/v1/runs", json={"template": "knowledge-qa", "question": NO_EVIDENCE_QUESTION},
                       headers=ACCOUNT).json()
    assert body["output"]["status"] == "no_sources"


def test_template_registration_needs_platform_role_and_rejects_duplicates(client):
    new = {"name": "travel-cited", "description": "Travel questions.", "gated": False, "frameworks": ["langgraph"]}
    assert client.post("/v1/templates", json=new, headers=ACCOUNT).status_code == 403
    created = client.post("/v1/templates", json=new, headers=PLATFORM)
    assert created.status_code == 201
    assert client.post("/v1/templates", json=new, headers=PLATFORM).status_code == 409
    names = [t["name"] for t in client.get("/v1/templates").json()]
    assert "travel-cited" in names and "research-cited" in names


def test_template_name_format_is_validated(client):
    bad = {"name": "Bad Name!", "description": "x", "gated": False}
    resp = client.post("/v1/templates", json=bad, headers=PLATFORM)
    assert resp.status_code == 422
    assert resp.json()["code"] == "validation_error"


def test_approvals_list_filters_by_status(client):
    _start(client, template="research-cited")
    pending = client.get("/v1/approvals", params={"status": "pending"}).json()
    assert len(pending) == 1 and pending[0]["status"] == "pending"
    assert client.get("/v1/approvals", params={"status": "approved"}).json() == []


def test_knowledge_search_endpoint_returns_sources(client):
    resp = client.get("/v1/knowledge/search", params={"q": "parental leave weeks", "top_k": 2})
    assert resp.status_code == 200
    assert resp.json()[0]["doc_id"] == "doc-001"


def test_knowledge_search_validates_query(client):
    assert client.get("/v1/knowledge/search", params={"q": ""}).status_code == 422


def test_app_builds_its_own_orchestrator_from_settings():
    from app.config import Settings
    from app.main import build_app

    with TestClient(build_app(settings=Settings(model_provider="offline"))) as c:
        assert c.get("/health/ready").json()["store"] == "memory"
        assert _start(c).json()["status"] == "succeeded"
