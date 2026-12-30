"""Domain functions: knowledge search, masking, approval records and the final answer shape.

Plain Python. The only place domain side effects happen (writes to the approvals store).
Errors are DomainError subclasses; the API and MCP server map them to {"code", "message"}.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from app.llm import NO_SOURCES
from app.store import Store

TOP_K = 3
DECISIONS = ("approve", "reject")
MAX_REASON = 300
_STOPWORDS = frozenset({
    "the", "and", "for", "how", "many", "what", "are", "does", "with", "from", "that", "this",
    "who", "when", "can", "you", "was", "were", "its", "not", "but", "all", "any", "which",
})
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_CARD = re.compile(r"\b(?:\d[ -]?){13,16}\b")
_PHONE = re.compile(r"\+?\d(?:[\s().-]?\d){9,14}")


class DomainError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code:
            self.code = code


class Unauthenticated(DomainError):
    status = 401
    code = "unauthenticated"


class Forbidden(DomainError):
    status = 403
    code = "forbidden"


class NotFound(DomainError):
    status = 404
    code = "not_found"


class Conflict(DomainError):
    status = 409
    code = "conflict"


class Invalid(DomainError):
    status = 422
    code = "validation_error"


class NodeFailure(Exception):
    """A workflow step failed. Reported as a failed run, never as a success."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def mask(text: str) -> str:
    """Mask emails, card-like and phone-like numbers before storage or display."""
    text = _EMAIL.sub("[email]", text)
    text = _CARD.sub("[card]", text)
    return _PHONE.sub("[phone]", text)


def _terms(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in _STOPWORDS}


def search_knowledge(store: Store, query: str, top_k: int = TOP_K) -> list[dict[str, Any]]:
    """Keyword-overlap search over approved documents. Returns numbered-ready source hits."""
    terms = _terms(query)
    if not terms:
        return []
    scored: list[tuple[float, dict[str, Any]]] = []
    for doc in store.list("document"):
        overlap = len(terms & _terms(f"{doc['title']} {doc['body']}"))
        if overlap:
            scored.append((overlap / len(terms), doc))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return [
        {
            "doc_id": doc["id"],
            "title": doc["title"],
            "source": doc["source"],
            "excerpt": mask(doc["body"])[:400],
            "score": round(score, 3),
        }
        for score, doc in scored[:top_k]
    ]


def approval_id_for(run_id: str) -> str:
    """One approval per run. Deterministic, so a resumed run finds the same record."""
    return f"apr-{run_id}"


def create_approval(store: Store, run_id: str, question: str, draft: str) -> dict[str, Any]:
    """Open a pending approval. Idempotent: an existing record for the run is returned unchanged."""
    approval_id = approval_id_for(run_id)
    existing = store.get("approval", approval_id)
    if existing is not None:
        return existing
    record = {
        "id": approval_id,
        "run_id": run_id,
        "status": "pending",
        "decision": None,
        "decided_by": None,
        "reason": None,
        "question": question,
        "draft": draft,
        "created_at": now_iso(),
        "decided_at": None,
    }
    return store.put("approval", record)


def record_decision(store: Store, approval_id: str, approver_id: str, decision: str,
                    reason: str | None) -> dict[str, Any]:
    """Record a human decision. A decided approval cannot be decided again."""
    if decision not in DECISIONS:
        raise Invalid("decision must be approve or reject", code="VALIDATION_ERROR")
    if not approver_id or not approver_id.strip():
        raise Invalid("approver id is required", code="APPROVER_REQUIRED")
    record = store.get("approval", approval_id)
    if record is None:
        raise NotFound("approval not found", code="APPROVAL_NOT_FOUND")
    if record["status"] != "pending":
        raise Conflict(f"approval is already {record['status']}", code="APPROVAL_DECIDED")
    record.update(
        status="approved" if decision == "approve" else "rejected",
        decision=decision,
        decided_by=approver_id.strip(),
        reason=mask((reason or "").strip())[:MAX_REASON],
        decided_at=now_iso(),
    )
    return store.put("approval", record)


def approval_view(record: dict[str, Any]) -> dict[str, Any]:
    """The part of a decided approval that goes into run output and the graph resume value."""
    return {
        "id": record["id"],
        "decision": record["decision"],
        "decided_by": record["decided_by"],
        "reason": record.get("reason") or "",
    }


def validate_approval_view(view: Any) -> None:
    """Gate check inside the approve node: no recorded decision means the node does not pass."""
    if not isinstance(view, dict) or view.get("decision") not in DECISIONS or not str(view.get("decided_by") or "").strip():
        raise Invalid("the approval step has no recorded decision", code="APPROVAL_REQUIRED")


def finalize_answer(draft: str, hits: list[dict[str, Any]], approval: dict[str, Any] | None) -> dict[str, Any]:
    """Shape the answer. Every answer cites at least one source, or says that none was found."""
    if approval is not None and approval.get("decision") == "reject":
        return {"status": "rejected", "answer": "", "citations": [], "approval": approval}
    if not hits:
        return {"status": "no_sources", "answer": NO_SOURCES, "citations": [], "approval": approval}
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", draft) if 1 <= int(n) <= len(hits)})
    text = draft
    if not cited:
        cited = [1]
        text = f"{draft} [1]"
    citations = [
        {"ref": n, "doc_id": hits[n - 1]["doc_id"], "title": hits[n - 1]["title"], "source": hits[n - 1]["source"]}
        for n in cited
    ]
    return {"status": "answered", "answer": mask(text), "citations": citations, "approval": approval}
