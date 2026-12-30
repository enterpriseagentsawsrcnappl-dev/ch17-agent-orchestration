"""The research agent: template registry, LangGraph graphs, and the orchestrator that runs them.

A template builds a LangGraph StateGraph:  retrieve -> reason -> [approve] -> answer.
The graph is compiled with a checkpointer, so LangGraph saves state after every node.
The approve node calls interrupt(): the run pauses until the orchestrator resumes it with a
decision that is already recorded in the approvals store. A failed run is resumed from its last
checkpoint (invoke with no input), so finished nodes are not run again.

The same templates can run through the Strands adapter (app/strands_adapter.py); both paths use
the same search, draft model and finalize step, so their outputs can be compared.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, RetryPolicy, interrupt

from app import tools
from app.config import Settings
from app.llm import ChatModel
from app.store import Store
from app.strands_adapter import run_with_strands
from app.tools import Conflict, DomainError, Invalid, NodeFailure, NotFound

log = logging.getLogger("orchestrator")

FRAMEWORKS = ("langgraph", "strands")
RUN_STATUSES = ("running", "waiting_approval", "succeeded", "rejected", "failed")


@dataclass(frozen=True)
class TemplateSpec:
    name: str
    description: str
    gated: bool
    frameworks: tuple[str, ...] = FRAMEWORKS


class TemplateRegistry:
    """Named templates. Registering a name that already exists is rejected."""

    def __init__(self, templates: tuple[TemplateSpec, ...] = ()) -> None:
        self._items: dict[str, TemplateSpec] = {}
        for spec in templates:
            self.register(spec)

    def register(self, spec: TemplateSpec) -> TemplateSpec:
        if spec.name in self._items:
            raise Conflict(f"template {spec.name} is already registered", code="TEMPLATE_EXISTS")
        if any(f not in FRAMEWORKS for f in spec.frameworks):
            raise Invalid("unknown framework in template", code="FRAMEWORK_UNSUPPORTED")
        self._items[spec.name] = spec
        return spec

    def get(self, name: str) -> TemplateSpec:
        if name not in self._items:
            raise NotFound(f"template {name} is not registered", code="TEMPLATE_NOT_FOUND")
        return self._items[name]

    def list(self) -> list[TemplateSpec]:
        return list(self._items.values())


BUILTIN_TEMPLATES = (
    TemplateSpec("research-cited", "Research question answered with citations after a human approval step.",
                 gated=True),
    TemplateSpec("knowledge-qa", "Knowledge question answered with citations; no approval step.", gated=False),
)


def default_registry() -> TemplateRegistry:
    return TemplateRegistry(BUILTIN_TEMPLATES)


class RunState(TypedDict, total=False):
    run_id: str
    question: str
    hits: list[dict[str, Any]]
    draft: str
    approval: dict[str, Any] | None
    output: dict[str, Any]
    trace: list[str]


def _maybe_fail(step: str, fail_at: str | None) -> None:
    if fail_at == step:
        raise NodeFailure(f"{step} step failed")


def build_graph(spec: TemplateSpec, *, store: Store, model: ChatModel, checkpointer: Any,
                fail_at: str | None = None):
    """Compile the LangGraph for a template. fail_at is a test and demo hook that fails one step."""

    def _trace(state: RunState, name: str) -> list[str]:
        return [*state.get("trace", []), name]

    def retrieve(state: RunState) -> dict[str, Any]:
        _maybe_fail("retrieve", fail_at)
        hits = tools.search_knowledge(store, state["question"], top_k=tools.TOP_K)
        return {"hits": hits, "trace": _trace(state, "retrieve")}

    def reason(state: RunState) -> dict[str, Any]:
        _maybe_fail("reason", fail_at)
        draft = model.draft(state["question"], state.get("hits", []))
        return {"draft": draft, "trace": _trace(state, "reason")}

    def approve(state: RunState) -> dict[str, Any]:
        # On the first pass this pauses the run. On resume, interrupt() returns the recorded decision.
        view = interrupt({"approval_id": tools.approval_id_for(state["run_id"]), "draft": state.get("draft", "")})
        tools.validate_approval_view(view)
        return {"approval": view, "trace": _trace(state, "approve")}

    def answer(state: RunState) -> dict[str, Any]:
        output = tools.finalize_answer(state.get("draft", ""), state.get("hits", []), state.get("approval"))
        return {"output": output, "trace": _trace(state, "answer")}

    graph = StateGraph(RunState)
    graph.add_node("retrieve", retrieve, retry_policy=RetryPolicy(max_attempts=2, retry_on=(ConnectionError, TimeoutError)))
    graph.add_node("reason", reason)
    graph.add_node("answer", answer)
    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "reason")
    if spec.gated:
        graph.add_node("approve", approve)
        graph.add_edge("reason", "approve")
        graph.add_edge("approve", "answer")
    else:
        graph.add_edge("reason", "answer")
    graph.add_edge("answer", END)
    return graph.compile(checkpointer=checkpointer)


def build_checkpointer(database_url: str | None) -> Any:  # pragma: no cover - PostgresSaver path
    if not database_url:
        return MemorySaver()
    import psycopg
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row

    conn = psycopg.connect(database_url, autocommit=True, prepare_threshold=0, row_factory=dict_row)
    saver = PostgresSaver(conn)
    saver.setup()
    return saver


def _now() -> str:
    return tools.now_iso()


class Orchestrator:
    def __init__(self, store: Store, model: ChatModel, *, registry: TemplateRegistry | None = None,
                 checkpointer: Any = None) -> None:
        self.store = store
        self.model = model
        self.registry = registry or default_registry()
        self.checkpointer = checkpointer if checkpointer is not None else MemorySaver()

    # ---- templates -------------------------------------------------------------
    def list_templates(self) -> list[TemplateSpec]:
        return self.registry.list()

    def register_template(self, spec: TemplateSpec) -> TemplateSpec:
        return self.registry.register(spec)

    # ---- runs ------------------------------------------------------------------
    def start_run(self, account_id: str, template: str, question: str, framework: str = "langgraph",
                  simulate_failure: str | None = None) -> dict[str, Any]:
        spec = self.registry.get(template)
        if framework not in spec.frameworks:
            raise Invalid(f"template {template} does not run on {framework}", code="FRAMEWORK_UNSUPPORTED")
        clean = tools.mask(question).strip()
        if not clean:
            raise Invalid("question is required", code="VALIDATION_ERROR")
        now = _now()
        run = {
            "id": str(uuid.uuid4()), "account_id": account_id, "template": template, "framework": framework,
            "question": clean, "status": "running", "approval_id": None, "output": None, "error": None,
            "trace": [], "created_at": now, "updated_at": now,
        }
        self.store.put("run", run)
        return self._advance(run, fail_at=simulate_failure, fresh=True)

    def get_run(self, account_id: str, run_id: str) -> dict[str, Any]:
        run = self.store.get("run", run_id)
        if run is None or run["account_id"] != account_id:
            raise NotFound("run not found", code="RUN_NOT_FOUND")
        return run

    def resume_run(self, account_id: str, run_id: str) -> dict[str, Any]:
        run = self.get_run(account_id, run_id)
        if run["status"] != "failed":
            raise Conflict(f"run is {run['status']}; only failed runs resume", code="RUN_NOT_FAILED")
        return self._advance(run)

    def pending_approvals(self) -> list[dict[str, Any]]:
        return self.list_approvals("pending")

    def list_approvals(self, status: str | None = None) -> list[dict[str, Any]]:
        items = self.store.list("approval")
        return [a for a in items if status is None or a["status"] == status]

    def decide(self, approver_id: str, approval_id: str, decision: str, reason: str | None = None) -> dict[str, Any]:
        approval = self.store.get("approval", approval_id)
        if approval is None:
            raise NotFound("approval not found", code="APPROVAL_NOT_FOUND")
        run = self.store.get("run", approval["run_id"])
        if run is None or run["status"] != "waiting_approval":
            raise Conflict("the run is not waiting for approval", code="RUN_NOT_WAITING")
        recorded = tools.record_decision(self.store, approval_id, approver_id, decision, reason)
        run = self._advance(run, resume=tools.approval_view(recorded))
        return {"approval": recorded, "run": run}

    # ---- execution -------------------------------------------------------------
    def _advance(self, run: dict[str, Any], *, fail_at: str | None = None, resume: dict[str, Any] | None = None,
                 fresh: bool = False) -> dict[str, Any]:
        spec = self.registry.get(run["template"])
        try:
            if run["framework"] == "langgraph":
                result = self._run_langgraph(run, spec, fail_at, resume, fresh)
            else:
                result = self._run_strands(run, spec, fail_at)
        except NodeFailure as exc:
            log.warning("run %s failed at a workflow step", run["id"])
            return self._save(run, status="failed", error={"code": "NODE_FAILED", "message": str(exc)},
                              trace=self._checkpoint_trace(run, spec))
        except DomainError as exc:
            return self._save(run, status="failed", error={"code": exc.code, "message": exc.message})
        except Exception:  # noqa: BLE001 - the run is failed; details go to the log, not the response
            log.exception("run %s crashed", run["id"])
            return self._save(run, status="failed", error={
                "code": "INTERNAL_ERROR",
                "message": "The run stopped unexpectedly. Resume it to continue from the last checkpoint.",
            })

        if result.get("paused"):
            tools.create_approval(self.store, run["id"], run["question"], result.get("draft", ""))
            return self._save(run, status="waiting_approval", approval_id=tools.approval_id_for(run["id"]),
                              trace=result["trace"])
        output = result["output"]
        status = "rejected" if output["status"] == "rejected" else "succeeded"
        return self._save(run, status=status, output=output, trace=result["trace"])

    def _save(self, run: dict[str, Any], *, status: str, output: dict[str, Any] | None = None,
              error: dict[str, str] | None = None, approval_id: str | None = None,
              trace: list[str] | None = None) -> dict[str, Any]:
        rec = {
            **run,
            "status": status,
            "output": output,
            "error": error,
            "approval_id": approval_id or run.get("approval_id"),
            "trace": trace if trace is not None else run.get("trace", []),
            "updated_at": _now(),
        }
        self.store.put("run", rec)
        return rec

    def _checkpoint_trace(self, run: dict[str, Any], spec: TemplateSpec) -> list[str]:
        if run["framework"] != "langgraph":
            return run.get("trace", [])
        graph = build_graph(spec, store=self.store, model=self.model, checkpointer=self.checkpointer)
        snapshot = graph.get_state({"configurable": {"thread_id": run["id"]}})
        return list(snapshot.values.get("trace", []))

    def _run_langgraph(self, run: dict[str, Any], spec: TemplateSpec, fail_at: str | None,
                       resume: dict[str, Any] | None, fresh: bool) -> dict[str, Any]:
        graph = build_graph(spec, store=self.store, model=self.model, checkpointer=self.checkpointer, fail_at=fail_at)
        config = {"configurable": {"thread_id": run["id"]}}
        if resume is not None:
            payload: Any = Command(resume=resume)
        elif fresh:
            payload = {"run_id": run["id"], "question": run["question"], "trace": []}
        else:
            payload = None  # resume from the last checkpoint
        graph.invoke(payload, config)
        snapshot = graph.get_state(config)
        values = snapshot.values
        if snapshot.next:
            return {"paused": True, "draft": values.get("draft", ""), "trace": list(values.get("trace", []))}
        return {"output": values["output"], "trace": list(values.get("trace", []))}

    def _run_strands(self, run: dict[str, Any], spec: TemplateSpec, fail_at: str | None) -> dict[str, Any]:
        approval = None
        record = self.store.get("approval", tools.approval_id_for(run["id"]))
        if record is not None and record["status"] != "pending":
            approval = tools.approval_view(record)
        return run_with_strands(question=run["question"], chat_model=self.model, store=self.store,
                                gated=spec.gated, approval=approval, fail_at=fail_at)


def build_orchestrator(settings: Settings, store: Store, model: ChatModel) -> Orchestrator:
    return Orchestrator(store, model, checkpointer=build_checkpointer(settings.database_url))
