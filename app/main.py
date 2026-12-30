"""HTTP API for the research orchestration agent. Swagger UI at /docs, OpenAPI at /openapi.json.

Identity comes from headers the gateway sets: X-Account-Id (required) and X-Roles (comma list).
Recording a decision needs role "approver"; registering a template needs role "platform".
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app import mcp_server
from app.agent import TemplateSpec, build_orchestrator
from app.config import Settings, get_settings
from app.llm import build_model
from app.seed import seed
from app.store import build_store
from app.tools import DomainError, Forbidden, Unauthenticated, search_knowledge

Framework = Literal["langgraph", "strands"]


class ErrorOut(BaseModel):
    code: str = Field(examples=["RUN_NOT_FOUND"])
    message: str = Field(examples=["run not found"])


class TemplateIn(BaseModel):
    name: str = Field(pattern=r"^[a-z][a-z0-9-]{2,39}$", examples=["policy-cited"])
    description: str = Field(min_length=1, max_length=200)
    gated: bool = Field(description="True when a human approval step must run before the answer.")
    frameworks: list[Framework] = Field(default_factory=lambda: ["langgraph", "strands"], min_length=1)


class TemplateOut(BaseModel):
    name: str
    description: str
    gated: bool
    frameworks: list[Framework]


class StartRunIn(BaseModel):
    template: str = Field(min_length=1, max_length=40, examples=["research-cited"])
    question: str = Field(min_length=1, max_length=1000,
                          examples=["How many weeks of paid parental leave are provided?"])
    framework: Framework = "langgraph"
    simulate_failure: Literal["retrieve", "reason"] | None = Field(
        default=None,
        description="Test and demo hook: fails the named step once so the resume path can be shown.")


class CitationOut(BaseModel):
    ref: int = Field(description="Number used in the answer text, such as [1].")
    doc_id: str
    title: str
    source: str


class ApprovalViewOut(BaseModel):
    id: str
    decision: Literal["approve", "reject"]
    decided_by: str
    reason: str = ""


class AnswerOut(BaseModel):
    status: Literal["answered", "no_sources", "rejected"]
    answer: str
    citations: list[CitationOut]
    approval: ApprovalViewOut | None = None


class RunOut(BaseModel):
    id: str
    template: str
    framework: Framework
    question: str
    status: Literal["running", "waiting_approval", "succeeded", "rejected", "failed"]
    approval_id: str | None = None
    output: AnswerOut | None = None
    error: ErrorOut | None = None
    trace: list[str] = Field(description="Workflow steps taken, in order. No personal data.")
    created_at: str
    updated_at: str


class ApprovalOut(BaseModel):
    id: str
    run_id: str
    status: Literal["pending", "approved", "rejected"]
    decision: Literal["approve", "reject"] | None = None
    decided_by: str | None = None
    reason: str | None = None
    question: str
    draft: str
    created_at: str
    decided_at: str | None = None


class DecisionIn(BaseModel):
    decision: Literal["approve", "reject"]
    reason: str | None = Field(default=None, max_length=300)


class DecisionOut(BaseModel):
    approval: ApprovalOut
    run: RunOut


class HitOut(BaseModel):
    doc_id: str
    title: str
    source: str
    excerpt: str
    score: float


def get_orchestrator(request: Request) -> Any:
    return request.app.state.orchestrator


def caller_account(x_account_id: str | None = Header(default=None, alias="X-Account-Id",
                                                     description="Verified account id set by the gateway.")) -> str:
    if not x_account_id:
        raise Unauthenticated("X-Account-Id header is required", code="unauthenticated")
    return x_account_id


def caller_roles(x_roles: str | None = Header(default=None, alias="X-Roles",
                                               description="Comma-separated roles set by the gateway.")) -> set[str]:
    return {r.strip() for r in (x_roles or "").split(",") if r.strip()}


def approver_account(account: str = Depends(caller_account), roles: set[str] = Depends(caller_roles)) -> str:
    if "approver" not in roles:
        raise Forbidden("role approver is required to record a decision", code="forbidden")
    return account


def platform_account(account: str = Depends(caller_account), roles: set[str] = Depends(caller_roles)) -> str:
    if "platform" not in roles:
        raise Forbidden("role platform is required to register a template", code="forbidden")
    return account


def _run_out(rec: dict[str, Any]) -> RunOut:
    data = {
        **rec,
        "output": AnswerOut(**rec["output"]) if rec.get("output") else None,
        "error": ErrorOut(**rec["error"]) if rec.get("error") else None,
    }
    return RunOut(**data)


def _approval_out(rec: dict[str, Any]) -> ApprovalOut:
    return ApprovalOut(**rec)


def build_app(orchestrator: Any = None, settings: Settings | None = None) -> FastAPI:
    """Create the app. Pass an orchestrator in tests; otherwise it is built from settings at startup."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if orchestrator is not None:
            app.state.orchestrator = orchestrator
        else:
            cfg = settings or get_settings()
            store = build_store(cfg)
            seed(store)
            app.state.orchestrator = build_orchestrator(cfg, store, build_model(cfg))
        mcp_server.bind(app.state.orchestrator)
        yield

    app = FastAPI(
        title="Research Orchestration Agent (ch17)",
        version="0.1.0",
        description="LangGraph research templates with checkpoints and a human approval gate; "
                    "the same templates also run through a Strands adapter.",
        lifespan=lifespan,
    )

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content={"code": exc.code, "message": exc.message})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0]
        where = ".".join(str(p) for p in first.get("loc", []) if p != "body")
        return JSONResponse(status_code=422, content={"code": "validation_error",
                                                      "message": f"{where}: {first.get('msg')}"})

    @app.get("/health/live", tags=["health"], summary="Liveness probe")
    def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", tags=["health"], summary="Readiness probe")
    def ready() -> dict[str, Any]:
        cfg = settings or get_settings()
        return {"status": "ok", "model": cfg.model_provider,
                "store": "postgres" if cfg.database_url else "memory"}

    @app.get("/v1/templates", response_model=list[TemplateOut], tags=["templates"],
             summary="List registered agent templates")
    def list_templates(orch: Any = Depends(get_orchestrator)) -> list[TemplateOut]:
        return [TemplateOut(name=s.name, description=s.description, gated=s.gated,
                            frameworks=list(s.frameworks)) for s in orch.list_templates()]

    @app.post("/v1/templates", response_model=TemplateOut, status_code=201, tags=["templates"],
              summary="Register a new agent template (platform role)",
              responses={403: {"model": ErrorOut}, 409: {"model": ErrorOut}})
    def register_template(body: TemplateIn, _: str = Depends(platform_account),
                          orch: Any = Depends(get_orchestrator)) -> TemplateOut:
        spec = orch.register_template(TemplateSpec(body.name, body.description, body.gated, tuple(body.frameworks)))
        return TemplateOut(name=spec.name, description=spec.description, gated=spec.gated,
                           frameworks=list(spec.frameworks))

    @app.post("/v1/runs", response_model=RunOut, status_code=201, tags=["runs"],
              summary="Start a research run; gated templates stop at the approval step",
              responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}, 422: {"model": ErrorOut}})
    def start_run(body: StartRunIn, account: str = Depends(caller_account),
                  orch: Any = Depends(get_orchestrator)) -> RunOut:
        rec = orch.start_run(account, body.template, body.question, body.framework, body.simulate_failure)
        return _run_out(rec)

    @app.get("/v1/runs/{run_id}", response_model=RunOut, tags=["runs"],
             summary="Get a run's status, trace and cited output",
             responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}})
    def get_run(run_id: str, account: str = Depends(caller_account), orch: Any = Depends(get_orchestrator)) -> RunOut:
        return _run_out(orch.get_run(account, run_id))

    @app.post("/v1/runs/{run_id}/resume", response_model=RunOut, tags=["runs"],
              summary="Resume a failed run from its last checkpoint",
              responses={401: {"model": ErrorOut}, 404: {"model": ErrorOut}, 409: {"model": ErrorOut}})
    def resume_run(run_id: str, account: str = Depends(caller_account),
                   orch: Any = Depends(get_orchestrator)) -> RunOut:
        return _run_out(orch.resume_run(account, run_id))

    @app.get("/v1/approvals", response_model=list[ApprovalOut], tags=["approvals"],
             summary="List approvals, optionally filtered by status")
    def list_approvals(status: Literal["pending", "approved", "rejected"] | None = None,
                       orch: Any = Depends(get_orchestrator)) -> list[ApprovalOut]:
        return [_approval_out(a) for a in orch.list_approvals(status)]

    @app.post("/v1/approvals/{approval_id}/decision", response_model=DecisionOut, tags=["approvals"],
              summary="Record an approve or reject decision and resume the run (approver role)",
              responses={403: {"model": ErrorOut}, 404: {"model": ErrorOut}, 409: {"model": ErrorOut},
                         422: {"model": ErrorOut}})
    def decide(approval_id: str, body: DecisionIn, approver: str = Depends(approver_account),
               orch: Any = Depends(get_orchestrator)) -> DecisionOut:
        result = orch.decide(approver, approval_id, body.decision, body.reason)
        return DecisionOut(approval=_approval_out(result["approval"]), run=_run_out(result["run"]))

    @app.get("/v1/knowledge/search", response_model=list[HitOut], tags=["knowledge"],
             summary="Search the approved demo knowledge documents",
             responses={401: {"model": ErrorOut}})
    def knowledge_search(q: str = Query(min_length=1, max_length=200, description="Search terms."),
                         top_k: int = Query(default=3, ge=1, le=10), orch: Any = Depends(get_orchestrator)) -> list[HitOut]:
        return [HitOut(**h) for h in search_knowledge(orch.store, q, top_k=max(1, min(top_k, 10)))]

    return app


app = build_app()
