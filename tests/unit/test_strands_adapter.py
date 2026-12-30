"""Strands adapter tests, offline (no provider, no network)."""

import asyncio
import json

import pytest

from app import tools
from app.llm import NO_SOURCES, OfflineModel
from app.strands_adapter import OfflineStrandsModel, _hits_from_messages, run_with_strands
from app.tools import NodeFailure
from tests.unit.conftest import QUESTION

HIT = {"doc_id": "doc-001", "title": "Leave policy", "source": "hr/leave-policy.md",
       "excerpt": "Sixteen weeks of paid leave apply.", "score": 1.0}


def _collect(model, messages):
    async def run():
        return [event async for event in model.stream(messages)]

    return asyncio.run(run())


def _tool_result(hits=None, status="success"):
    body = {"hits": hits} if hits is not None else "boom"
    part = {"text": json.dumps(body)} if hits is not None else {"text": body}
    return {"role": "user", "content": [{"toolResult": {"toolUseId": "tu-search-1", "status": status,
                                                         "content": [part]}}]}


def test_offline_model_first_turn_asks_for_the_knowledge_search_tool():
    events = _collect(OfflineStrandsModel(QUESTION, OfflineModel()), [])
    assert events[1]["contentBlockStart"]["start"]["toolUse"]["name"] == "knowledge_search"
    tool_input = json.loads(events[2]["contentBlockDelta"]["delta"]["toolUse"]["input"])
    assert tool_input == {"query": QUESTION, "top_k": tools.TOP_K}
    assert events[4] == {"messageStop": {"stopReason": "tool_use"}}


def test_offline_model_second_turn_drafts_from_the_tool_result():
    events = _collect(OfflineStrandsModel(QUESTION, OfflineModel()), [_tool_result([HIT])])
    text = events[2]["contentBlockDelta"]["delta"]["text"]
    assert text.endswith("[1]")
    assert events[4] == {"messageStop": {"stopReason": "end_turn"}}


def test_offline_model_without_hits_says_no_sources():
    events = _collect(OfflineStrandsModel(QUESTION, OfflineModel()), [_tool_result([])])
    assert events[2]["contentBlockDelta"]["delta"]["text"] == NO_SOURCES


def test_offline_model_always_ends_with_usage_metadata():
    events = _collect(OfflineStrandsModel(QUESTION, OfflineModel()), [])
    assert "metadata" in events[-1]


def test_offline_model_reason_failure_is_raised():
    model = OfflineStrandsModel(QUESTION, OfflineModel(), fail_at="reason")
    with pytest.raises(NodeFailure):
        _collect(model, [_tool_result([HIT])])


def test_offline_model_config_and_setters():
    model = OfflineStrandsModel(QUESTION, OfflineModel())
    assert model.get_config()["model_id"].startswith("strands-offline-over-")
    assert model.update_config(temperature=0) is None


def test_structured_output_is_not_supported():
    async def run():
        async for _ in OfflineStrandsModel(QUESTION, OfflineModel()).structured_output():
            pass

    with pytest.raises(NotImplementedError):
        asyncio.run(run())


def test_hits_from_messages_parses_text_json_and_failed_tools():
    assert _hits_from_messages([]) is None
    assert _hits_from_messages([_tool_result([HIT])]) == [HIT]
    assert _hits_from_messages([_tool_result(status="error")]) == []
    assert _hits_from_messages([{"role": "user", "content": [{"toolResult": {
        "status": "success", "content": [{"json": {"hits": [HIT]}}]}}]}]) == [HIT]
    assert _hits_from_messages([{"role": "user", "content": [{"toolResult": {
        "status": "success", "content": [{"image": "x"}]}}]}]) == []


def test_run_with_strands_pauses_then_completes_after_approval(store):
    paused = run_with_strands(question=QUESTION, chat_model=OfflineModel(), store=store, gated=True, approval=None)
    assert paused["paused"] is True
    assert paused["trace"] == ["retrieve", "reason"]
    assert paused["draft"].endswith("[1]")

    approval = {"id": "apr-1", "decision": "approve", "decided_by": "approver-demo-01", "reason": ""}
    done = run_with_strands(question=QUESTION, chat_model=OfflineModel(), store=store, gated=True, approval=approval)
    assert done["output"]["status"] == "answered"
    assert done["trace"] == ["retrieve", "reason", "approve", "answer"]


def test_run_with_strands_rejection_gives_no_answer(store):
    approval = {"id": "apr-1", "decision": "reject", "decided_by": "approver-demo-01", "reason": "no"}
    out = run_with_strands(question=QUESTION, chat_model=OfflineModel(), store=store, gated=True, approval=approval)
    assert out["output"]["status"] == "rejected"


def test_run_with_strands_retrieve_failure_is_not_success(store):
    with pytest.raises(NodeFailure) as exc:
        run_with_strands(question=QUESTION, chat_model=OfflineModel(), store=store, gated=False,
                         approval=None, fail_at="retrieve")
    assert "retrieve" in str(exc.value)


def test_run_with_strands_reason_failure_is_not_success(store):
    with pytest.raises(NodeFailure):
        run_with_strands(question=QUESTION, chat_model=OfflineModel(), store=store, gated=False,
                         approval=None, fail_at="reason")
