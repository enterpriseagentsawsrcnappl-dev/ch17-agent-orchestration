"""LangGraph and orchestrator behaviour that is specific to one framework or to the registry."""

import pytest
from langgraph.checkpoint.memory import MemorySaver

from app import agent as agent_module
from app import tools
from app.agent import BUILTIN_TEMPLATES, Orchestrator, TemplateSpec, build_checkpointer, default_registry
from app.llm import OfflineModel
from app.tools import Conflict, Invalid, NotFound
from tests.unit.conftest import QUESTION


def test_registry_loads_builtin_templates():
    names = [t.name for t in default_registry().list()]
    assert names == [t.name for t in BUILTIN_TEMPLATES]
    assert default_registry().get("research-cited").gated is True
    assert default_registry().get("knowledge-qa").gated is False


def test_registry_rejects_duplicate_template_name(orch):
    with pytest.raises(Conflict) as exc:
        orch.register_template(TemplateSpec("knowledge-qa", "again", gated=False))
    assert exc.value.code == "TEMPLATE_EXISTS"


def test_registry_rejects_unknown_framework(orch):
    with pytest.raises(Invalid) as exc:
        orch.register_template(TemplateSpec("bad-framework", "x", gated=False, frameworks=("autogen",)))
    assert exc.value.code == "FRAMEWORK_UNSUPPORTED"


def test_unknown_template_is_not_found(orch):
    with pytest.raises(NotFound) as exc:
        orch.start_run("acct-demo-001", "no-such-template", QUESTION)
    assert exc.value.code == "TEMPLATE_NOT_FOUND"


def test_host_can_register_a_template_and_run_it(orch):
    orch.register_template(TemplateSpec("travel-cited", "Travel questions with citations.", gated=False,
                                        frameworks=("langgraph",)))
    run = orch.start_run("acct-demo-001", "travel-cited", "How many hours for economy class flights?")
    assert run["status"] == "succeeded"
    assert run["output"]["citations"][0]["doc_id"] == "doc-006"


def test_start_run_rejects_framework_the_template_does_not_support(orch):
    orch.register_template(TemplateSpec("lg-only", "LangGraph only.", gated=False, frameworks=("langgraph",)))
    with pytest.raises(Invalid) as exc:
        orch.start_run("acct-demo-001", "lg-only", QUESTION, framework="strands")
    assert exc.value.code == "FRAMEWORK_UNSUPPORTED"


def test_start_run_rejects_a_blank_question(orch):
    with pytest.raises(Invalid):
        orch.start_run("acct-demo-001", "knowledge-qa", "   ")


def test_question_is_masked_before_it_is_stored(orch):
    run = orch.start_run("acct-demo-001", "knowledge-qa", "Parental leave for jo.doe@example.test?")
    assert "jo.doe" not in run["question"]
    assert "[email]" in run["question"]


def test_checkpoint_is_saved_after_each_node(orch):
    run = orch.start_run("acct-demo-001", "research-cited", QUESTION)
    checkpoints = list(orch.checkpointer.list({"configurable": {"thread_id": run["id"]}}))
    assert len(checkpoints) >= 3  # input, after retrieve, after reason


def test_resume_from_checkpoint_does_not_search_again(orch, monkeypatch):
    calls = {"search": 0}
    real_search = tools.search_knowledge

    def counting_search(*args, **kwargs):
        calls["search"] += 1
        return real_search(*args, **kwargs)

    monkeypatch.setattr(tools, "search_knowledge", counting_search)
    failed = orch.start_run("acct-demo-001", "knowledge-qa", QUESTION, simulate_failure="reason")
    assert failed["status"] == "failed"
    assert calls["search"] == 1
    resumed = orch.resume_run("acct-demo-001", failed["id"])
    assert resumed["status"] == "succeeded"
    assert calls["search"] == 1, "retrieve finished before the failure and must not run again"


def test_unexpected_error_is_reported_as_internal_error(store, monkeypatch):
    model = OfflineModel()

    def broken_draft(question, hits):
        raise RuntimeError("model endpoint exploded with secret=abc")

    monkeypatch.setattr(model, "draft", broken_draft)
    orch = Orchestrator(store, model, checkpointer=MemorySaver())
    run = orch.start_run("acct-demo-001", "knowledge-qa", QUESTION)
    assert run["status"] == "failed"
    assert run["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in run["error"]["message"]


def test_decision_on_a_run_that_is_not_waiting_conflicts(orch, store):
    run = orch.start_run("acct-demo-001", "knowledge-qa", QUESTION)
    tools.create_approval(store, run["id"], QUESTION, "draft")
    with pytest.raises(Conflict) as exc:
        orch.decide("approver-demo-01", tools.approval_id_for(run["id"]), "approve", None)
    assert exc.value.code == "RUN_NOT_WAITING"
    assert store.get("approval", tools.approval_id_for(run["id"]))["status"] == "pending"


def test_get_run_hides_runs_of_other_accounts(orch):
    run = orch.start_run("acct-demo-001", "knowledge-qa", QUESTION)
    with pytest.raises(NotFound):
        orch.get_run("acct-demo-002", run["id"])


def test_pending_approvals_lists_only_pending(orch):
    gated = orch.start_run("acct-demo-001", "research-cited", QUESTION)
    orch.start_run("acct-demo-001", "research-cited", QUESTION)
    orch.decide("approver-demo-01", gated["approval_id"], "approve", None)
    pending = orch.pending_approvals()
    assert len(pending) == 1
    assert pending[0]["status"] == "pending"


def test_build_checkpointer_defaults_to_memory():
    assert isinstance(build_checkpointer(None), MemorySaver)


def test_builtin_templates_are_not_duplicated_by_default_registry():
    assert len(default_registry().list()) == len(agent_module.BUILTIN_TEMPLATES)


def test_domain_error_inside_a_step_fails_the_run_with_its_code(orch, monkeypatch):
    def refuse(*args, **kwargs):
        raise Invalid("answer refused by policy", code="POLICY_DENIED")

    monkeypatch.setattr(tools, "finalize_answer", refuse)
    run = orch.start_run("acct-demo-001", "knowledge-qa", QUESTION)
    assert run["status"] == "failed"
    assert run["error"] == {"code": "POLICY_DENIED", "message": "answer refused by policy"}
