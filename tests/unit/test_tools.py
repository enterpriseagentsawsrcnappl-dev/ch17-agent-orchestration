import pytest

from app import tools
from app.llm import NO_SOURCES, OfflineModel
from app.seed import seed
from app.store import MemoryStore
from app.tools import Conflict, Invalid, NotFound
from tests.unit.conftest import NO_EVIDENCE_QUESTION


@pytest.fixture
def store():
    s = MemoryStore()
    seed(s)
    return s


def test_mask_hides_email_phone_and_card_numbers():
    text = "Mail jo.doe@example.test or call +1 555 010 9999, card 4111 1111 1111 1111."
    masked = tools.mask(text)
    assert "jo.doe@example.test" not in masked
    assert "555 010 9999" not in masked
    assert "4111" not in masked
    assert "[email]" in masked and "[phone]" in masked and "[card]" in masked


def test_mask_keeps_dates_and_short_numbers():
    assert tools.mask("Policy dated 2026-12-30, 500 USD") == "Policy dated 2026-12-30, 500 USD"


def test_search_ranks_by_term_overlap_and_caps_top_k(store):
    hits = tools.search_knowledge(store, "parental leave weeks", top_k=2)
    assert hits[0]["doc_id"] == "doc-001"
    assert len(hits) <= 2
    assert hits[0]["score"] > 0


def test_search_with_only_stopwords_returns_nothing(store):
    assert tools.search_knowledge(store, "how many are the") == []


def test_search_unknown_topic_returns_no_hits(store):
    assert tools.search_knowledge(store, NO_EVIDENCE_QUESTION) == []


def test_create_approval_is_idempotent_per_run(store):
    first = tools.create_approval(store, "run-1", "q", "draft")
    second = tools.create_approval(store, "run-1", "other", "other draft")
    assert first["id"] == second["id"] == tools.approval_id_for("run-1")
    assert second["question"] == "q"
    assert len(store.list("approval")) == 1


def test_record_decision_rejects_unknown_decision(store):
    tools.create_approval(store, "run-1", "q", "d")
    with pytest.raises(Invalid):
        tools.record_decision(store, tools.approval_id_for("run-1"), "approver-1", "maybe", None)


def test_record_decision_requires_approver_id(store):
    tools.create_approval(store, "run-1", "q", "d")
    with pytest.raises(Invalid) as exc:
        tools.record_decision(store, tools.approval_id_for("run-1"), "  ", "approve", None)
    assert exc.value.code == "APPROVER_REQUIRED"


def test_record_decision_stores_status_and_masks_reason(store):
    tools.create_approval(store, "run-1", "q", "d")
    rec = tools.record_decision(store, tools.approval_id_for("run-1"), "approver-1", "reject",
                                "Contact jo.doe@example.test first")
    assert rec["status"] == "rejected" and rec["decision"] == "reject"
    assert rec["decided_by"] == "approver-1"
    assert "jo.doe" not in rec["reason"]


def test_record_decision_twice_conflicts(store):
    tools.create_approval(store, "run-1", "q", "d")
    tools.record_decision(store, tools.approval_id_for("run-1"), "approver-1", "approve", None)
    with pytest.raises(Conflict) as exc:
        tools.record_decision(store, tools.approval_id_for("run-1"), "approver-2", "reject", None)
    assert exc.value.code == "APPROVAL_DECIDED"


def test_record_decision_unknown_approval_is_not_found(store):
    with pytest.raises(NotFound):
        tools.record_decision(store, "apr-missing", "approver-1", "approve", None)


def test_validate_approval_view_refuses_missing_decision():
    with pytest.raises(Invalid) as exc:
        tools.validate_approval_view(None)
    assert exc.value.code == "APPROVAL_REQUIRED"
    with pytest.raises(Invalid):
        tools.validate_approval_view({"decision": "approve", "decided_by": ""})
    tools.validate_approval_view({"decision": "approve", "decided_by": "approver-1"})


def test_finalize_answer_cites_only_valid_references():
    hits = [{"doc_id": "doc-001", "title": "A", "source": "a.md"}, {"doc_id": "doc-002", "title": "B", "source": "b.md"}]
    out = tools.finalize_answer("First claim [2] and an invented one [9].", hits, None)
    assert out["status"] == "answered"
    assert [c["ref"] for c in out["citations"]] == [2]
    assert out["citations"][0]["doc_id"] == "doc-002"


def test_finalize_answer_cites_first_source_when_draft_has_no_marker():
    hits = [{"doc_id": "doc-001", "title": "A", "source": "a.md"}]
    out = tools.finalize_answer("A claim without a marker.", hits, None)
    assert out["answer"].endswith("[1]")
    assert out["citations"][0]["ref"] == 1


def test_finalize_answer_reject_gives_no_answer():
    approval = {"id": "apr-1", "decision": "reject", "decided_by": "approver-1", "reason": ""}
    out = tools.finalize_answer("draft [1]", [{"doc_id": "d", "title": "t", "source": "s"}], approval)
    assert out == {"status": "rejected", "answer": "", "citations": [], "approval": approval}


def test_finalize_answer_without_sources_says_none_found():
    out = tools.finalize_answer("anything", [], None)
    assert out["status"] == "no_sources"
    assert out["answer"] == NO_SOURCES
    assert out["citations"] == []


def test_offline_model_numbers_sources_and_handles_empty(store):
    model = OfflineModel()
    assert model.draft("q", []) == NO_SOURCES
    hits = tools.search_knowledge(store, "parental leave weeks")
    draft = model.draft("q", hits)
    assert draft.endswith("[1]")
    assert model.draft("q", hits) == draft  # deterministic
