"""MCP server exposing the orchestration tools (Model Context Protocol, official Python SDK / FastMCP).

Run over stdio for an MCP client:  python -m app.mcp_server
The orchestrator is injected by the host (bind). The account and approver identities come from the
host, which must verify them. A model's text never sets them.
Every tool calls the same Orchestrator methods as the REST routes.
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.agent import Orchestrator, TemplateSpec
from app.tools import search_knowledge

mcp = FastMCP("research-orchestration")
_orch: Orchestrator | None = None


def bind(orchestrator: Orchestrator) -> None:
    global _orch
    _orch = orchestrator


def _o() -> Orchestrator:
    if _orch is None:
        raise RuntimeError("orchestrator is not bound; start the API or call bind() first")
    return _orch


def _spec_dict(spec: TemplateSpec) -> dict[str, Any]:
    return {"name": spec.name, "description": spec.description, "gated": spec.gated,
            "frameworks": list(spec.frameworks)}


@mcp.tool(name="template.list")
def template_list() -> list[dict[str, Any]]:
    """Registered agent templates, with whether each one has a human approval gate."""
    return [_spec_dict(s) for s in _o().list_templates()]


@mcp.tool(name="run.start")
def run_start(account_id: str, template: str, question: str, framework: str = "langgraph") -> dict[str, Any]:
    """Start a research run for a verified account. Gated templates pause for approval."""
    return _o().start_run(account_id, template, question, framework)


@mcp.tool(name="run.get")
def run_get(account_id: str, run_id: str) -> dict[str, Any]:
    """Status, trace and cited output of a run owned by the verified account."""
    return _o().get_run(account_id, run_id)


@mcp.tool(name="run.resume")
def run_resume(account_id: str, run_id: str) -> dict[str, Any]:
    """Resume a failed run from its last checkpoint."""
    return _o().resume_run(account_id, run_id)


@mcp.tool(name="approval.pending")
def approval_pending() -> list[dict[str, Any]]:
    """Approvals waiting for a human decision."""
    return _o().pending_approvals()


@mcp.tool(name="approval.decide")
def approval_decide(approver_id: str, approval_id: str, decision: str, reason: str = "") -> dict[str, Any]:
    """Record an approve or reject decision. approver_id must be the host-verified approver."""
    return _o().decide(approver_id, approval_id, decision, reason or None)


@mcp.tool(name="knowledge.search")
def knowledge_search(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Approved knowledge documents that match the query, with source ids for citation."""
    return search_knowledge(_o().store, query, top_k=top_k)


if __name__ == "__main__":
    mcp.run()
