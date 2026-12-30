"""Shared template test suite. Every case runs once per framework (LangGraph and Strands).

Acceptance criteria covered here:
  - a run resumed from a checkpoint produces the same final state as an uninterrupted run
  - an approval node cannot be passed without a recorded decision
  - both frameworks pass the shared template suite
  - every answer cites at least one source or says none was found
"""

import pytest

from app.llm import NO_SOURCES
from app.tools import Conflict, Invalid, NotFound
from tests.unit.conftest import QUESTION, NO_EVIDENCE_QUESTION

FRAMEWORKS = ["langgraph", "strands"]
GATED = "research-cited"
UNGATED = "knowledge-qa"


def _start(orch, template, framework, question=QUESTION, **kwargs):
    return orch.start_run("acct-demo-001", template, question, framework, **kwargs)


def _without_approval_id(output):
    """Approval ids embed the run id, so compare outputs with the approval id removed."""
    if output and output.get("approval"):
        return {**output, "approval": {k: v for k, v in output["approval"].items() if k != "id"}}
    return output


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_answer_cites_a_source(orch, framework):
    run = _start(orch, UNGATED, framework)
    assert run["status"] == "succeeded"
    assert run["output"]["status"] == "answered"
    assert run["output"]["citations"], "an answer must cite at least one source"
    assert run["output"]["citations"][0]["doc_id"] == "doc-001"


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_no_evidence_says_none_was_found(orch, framework):
    run = _start(orch, UNGATED, framework, question=NO_EVIDENCE_QUESTION)
    assert run["status"] == "succeeded"
    assert run["output"]["status"] == "no_sources"
    assert run["output"]["answer"] == NO_SOURCES
    assert run["output"]["citations"] == []


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_gated_run_pauses_before_the_answer(orch, store, framework):
    run = _start(orch, GATED, framework)
    assert run["status"] == "waiting_approval"
    assert run["output"] is None
    assert "answer" not in run["trace"]
    approval = store.get("approval", run["approval_id"])
    assert approval["status"] == "pending"
    assert approval["draft"]


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_approval_node_cannot_be_passed_without_a_recorded_decision(orch, store, framework):
    run = _start(orch, GATED, framework)
    with pytest.raises(Conflict):
        orch.resume_run("acct-demo-001", run["id"])  # only failed runs resume
    with pytest.raises(Invalid):
        orch.decide("approver-demo-01", run["approval_id"], "maybe", None)
    with pytest.raises(NotFound):
        orch.decide("approver-demo-01", "apr-missing", "approve", None)
    still = orch.get_run("acct-demo-001", run["id"])
    assert still["status"] == "waiting_approval"
    assert still["output"] is None
    assert store.get("approval", run["approval_id"])["status"] == "pending"


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_approve_completes_with_a_cited_answer(orch, framework):
    run = _start(orch, GATED, framework)
    result = orch.decide("approver-demo-01", run["approval_id"], "approve", "Reviewed")
    assert result["approval"]["status"] == "approved"
    assert result["run"]["status"] == "succeeded"
    output = result["run"]["output"]
    assert output["status"] == "answered"
    assert output["citations"][0]["doc_id"] == "doc-001"
    assert output["approval"]["decided_by"] == "approver-demo-01"


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_reject_ends_the_run_without_an_answer(orch, framework):
    run = _start(orch, GATED, framework)
    result = orch.decide("approver-demo-01", run["approval_id"], "reject", "Not for release")
    assert result["run"]["status"] == "rejected"
    assert result["run"]["output"]["status"] == "rejected"
    assert result["run"]["output"]["answer"] == ""
    assert result["run"]["output"]["citations"] == []


@pytest.mark.parametrize("framework", FRAMEWORKS)
@pytest.mark.parametrize("step", ["retrieve", "reason"])
def test_step_failure_is_reported_as_failed_not_success(orch, framework, step):
    run = _start(orch, UNGATED, framework, simulate_failure=step)
    assert run["status"] == "failed"
    assert run["error"]["code"] == "NODE_FAILED"
    assert run["output"] is None


@pytest.mark.parametrize("framework", FRAMEWORKS)
@pytest.mark.parametrize("template", [UNGATED, GATED])
def test_resumed_run_matches_uninterrupted_run(orch, framework, template):
    reference = _start(orch, template, framework)
    if template == GATED:
        reference = orch.decide("approver-demo-01", reference["approval_id"], "approve", "ok")["run"]

    failed = _start(orch, template, framework, simulate_failure="reason")
    assert failed["status"] == "failed"
    resumed = orch.resume_run("acct-demo-001", failed["id"])
    if template == GATED:
        assert resumed["status"] == "waiting_approval"
        resumed = orch.decide("approver-demo-01", resumed["approval_id"], "approve", "ok")["run"]

    assert resumed["status"] == "succeeded"
    assert _without_approval_id(resumed["output"]) == _without_approval_id(reference["output"])


@pytest.mark.parametrize("framework", FRAMEWORKS)
def test_resume_of_a_succeeded_run_conflicts(orch, framework):
    run = _start(orch, UNGATED, framework)
    with pytest.raises(Conflict) as exc:
        orch.resume_run("acct-demo-001", run["id"])
    assert exc.value.code == "RUN_NOT_FAILED"


@pytest.mark.parametrize("template", [UNGATED, GATED])
def test_both_frameworks_give_the_same_answer(orch, template):
    results = {}
    for framework in FRAMEWORKS:
        run = _start(orch, template, framework)
        if template == GATED:
            run = orch.decide("approver-demo-01", run["approval_id"], "approve", "ok")["run"]
        results[framework] = _without_approval_id(run["output"])
    assert results["langgraph"] == results["strands"]
