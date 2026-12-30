import asyncio
import json

import pytest

from app import mcp_server
from tests.unit.conftest import QUESTION

EXPECTED_TOOLS = {"template.list", "run.start", "run.get", "run.resume",
                  "approval.pending", "approval.decide", "knowledge.search"}


@pytest.fixture
def bound(orch):
    mcp_server.bind(orch)
    yield orch
    mcp_server._orch = None


def _call(name, args):
    result = asyncio.run(mcp_server.mcp.call_tool(name, args))
    content = result[0] if isinstance(result, tuple) else result
    return json.loads(content[0].text) if hasattr(content[0], "text") else content


def test_mcp_tool_list_contains_the_orchestration_tools():
    names = {t.name for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert EXPECTED_TOOLS <= names


def test_mcp_knowledge_search_returns_a_source(bound):
    payload = _call("knowledge.search", {"query": "parental leave weeks", "top_k": 1})
    text = json.dumps(payload)
    assert "doc-001" in text


def test_mcp_start_and_get_run_use_the_same_orchestrator(bound):
    started = _call("run.start", {"account_id": "acct-demo-001", "template": "knowledge-qa", "question": QUESTION})
    assert "succeeded" in json.dumps(started)
    run_id = started["id"] if isinstance(started, dict) else None
    if run_id:
        fetched = _call("run.get", {"account_id": "acct-demo-001", "run_id": run_id})
        assert "succeeded" in json.dumps(fetched)


def test_mcp_template_list_marks_gated_templates(bound):
    text = json.dumps(_call("template.list", {}))
    assert "research-cited" in text and "gated" in text


def test_mcp_decide_records_a_decision_for_a_gated_run(bound):
    started = bound.start_run("acct-demo-001", "research-cited", QUESTION)
    decided = _call("approval.decide", {"approver_id": "approver-demo-01", "approval_id": started["approval_id"],
                                        "decision": "approve", "reason": "ok"})
    assert "succeeded" in json.dumps(decided)


def test_mcp_tools_fail_clearly_when_not_bound():
    mcp_server._orch = None
    with pytest.raises(Exception) as exc:
        _call("template.list", {})
    assert "not bound" in str(exc.value)


def test_mcp_resume_and_pending_approvals(bound):
    failed = bound.start_run("acct-demo-001", "knowledge-qa", QUESTION, simulate_failure="retrieve")
    resumed = _call("run.resume", {"account_id": "acct-demo-001", "run_id": failed["id"]})
    assert "succeeded" in json.dumps(resumed)
    gated = bound.start_run("acct-demo-001", "research-cited", QUESTION)
    assert gated["approval_id"] in json.dumps(_call("approval.pending", {}))
