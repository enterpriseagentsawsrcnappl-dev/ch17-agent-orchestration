"""Strands Agents adapter: runs the same research templates through a strands.Agent.

The Strands agent has one tool, knowledge_search, which calls the same tools.search_knowledge as
LangGraph. The draft comes from the same chat model and the answer from the same finalize_answer,
so the two frameworks can be compared under one test suite.

Known difference: Strands has no checkpointer in this release. A failed Strands run is resumed by
running the agent again, not from a checkpoint. Tests compare final outputs, not intermediate state.
Offline model: OfflineStrandsModel emits Converse-format events (one tool call, then the answer),
so no network is needed. Failures are never reported as success.
"""

from __future__ import annotations

import json
from typing import Any, AsyncIterable

from strands import Agent, tool
from strands.models.model import Model

from app import tools
from app.llm import ChatModel
from app.store import Store
from app.tools import NodeFailure

SYSTEM_PROMPT = (
    "Research the question using the knowledge_search tool. Answer only from the returned sources "
    "and cite them as [n]. Say so when the sources do not answer the question."
)


class OfflineStrandsModel(Model):
    """Deterministic stand-in for a provider: searches once, then drafts from the result."""

    def __init__(self, question: str, chat_model: ChatModel, fail_at: str | None = None) -> None:
        self._question = question
        self._chat_model = chat_model
        self._fail_at = fail_at

    def get_config(self) -> dict[str, Any]:
        return {"model_id": f"strands-offline-over-{self._chat_model.name}"}

    def update_config(self, **model_config: Any) -> None:
        return None

    async def stream(self, messages: Any, tool_specs: Any = None, system_prompt: Any = None,
                     **kwargs: Any) -> AsyncIterable[Any]:
        hits = _hits_from_messages(messages)
        yield {"messageStart": {"role": "assistant"}}
        if hits is None:
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": "tu-search-1", "name": "knowledge_search"}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(
                {"query": self._question, "top_k": tools.TOP_K})}}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use"}}
        else:
            if self._fail_at == "reason":
                raise NodeFailure("reason step failed")
            text = self._chat_model.draft(self._question, hits)
            yield {"contentBlockStart": {"start": {}}}
            yield {"contentBlockDelta": {"delta": {"text": text}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "end_turn"}}
        yield {"metadata": {"usage": {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0},
                            "metrics": {"latencyMs": 0}}}

    async def structured_output(self, *args: Any, **kwargs: Any) -> AsyncIterable[Any]:  # pragma: no cover
        raise NotImplementedError("structured output is not used by the research templates")
        yield  # marks this as an async generator


def _hits_from_messages(messages: Any) -> list[dict[str, Any]] | None:
    """None before the tool ran. After it: the hits, or an empty list when the tool failed."""
    for message in reversed(list(messages)):
        for block in message.get("content", []):
            if "toolResult" in block:
                result = block["toolResult"]
                if result.get("status") != "success":
                    return []
                for part in result.get("content", []):
                    if "json" in part:
                        return list(part["json"].get("hits", []))
                    if "text" in part:
                        return list(json.loads(part["text"]).get("hits", []))
                return []
    return None


def run_with_strands(*, question: str, chat_model: ChatModel, store: Store, gated: bool,
                     approval: dict[str, Any] | None, fail_at: str | None = None) -> dict[str, Any]:
    """Run one research question through Strands.

    Returns {"paused": True, "draft", "trace"} while the approval is pending, or {"output", "trace"}.
    """
    collected: list[dict[str, Any]] = []
    errors: list[Exception] = []

    @tool(name="knowledge_search", description="Search approved knowledge documents; returns numbered sources.")
    def knowledge_search(query: str, top_k: int = tools.TOP_K) -> dict[str, Any]:
        try:
            if fail_at == "retrieve":
                raise NodeFailure("retrieve step failed")
            hits = tools.search_knowledge(store, query, top_k=top_k)
        except Exception as exc:
            errors.append(exc)
            raise
        collected[:] = hits
        return {"hits": hits}

    agent = Agent(model=OfflineStrandsModel(question, chat_model, fail_at), tools=[knowledge_search],
                  system_prompt=SYSTEM_PROMPT, callback_handler=None, name="research-cited")
    try:
        draft = str(agent(question)).strip()
    except Exception as exc:  # noqa: BLE001 - any failure inside the Strands call fails the run
        raise NodeFailure("reason step failed") from exc
    if errors:
        raise NodeFailure("retrieve step failed")

    trace = ["retrieve", "reason"]
    if gated:
        if approval is None:
            return {"paused": True, "draft": draft, "trace": trace}
        trace.append("approve")
    trace.append("answer")
    return {"output": tools.finalize_answer(draft, collected, approval), "trace": trace}
