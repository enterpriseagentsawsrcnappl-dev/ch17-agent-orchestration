"""Synthetic demo knowledge only. Company names and sources are invented."""

from app.store import Store

DOCUMENTS = [
    {
        "id": "doc-001",
        "title": "Leave policy",
        "source": "hr/leave-policy.md",
        "body": "Example Retail Ltd offers sixteen weeks of paid parental leave for eligible employees. "
                "Leave requests are approved by the line manager before the leave starts.",
    },
    {
        "id": "doc-002",
        "title": "Expense policy",
        "source": "finance/expense-policy.md",
        "body": "Expenses above 500 USD need a second approver before payment. "
                "Receipts are kept for seven years.",
    },
    {
        "id": "doc-003",
        "title": "Payments incident runbook",
        "source": "ops/payments-incident-runbook.md",
        "body": "During a payments outage the on-call engineer pages the incident channel within 10 minutes. "
                "The engineer then opens a status page update.",
    },
    {
        "id": "doc-004",
        "title": "Approval policy",
        "source": "governance/approval-policy.md",
        "body": "Approvers must record a decision with a reason. "
                "A run cannot continue past an approval step until a decision is recorded.",
    },
    {
        "id": "doc-005",
        "title": "Data handling standard",
        "source": "security/data-handling.md",
        "body": "Customer emails, phone numbers and card numbers are masked before they are stored "
                "or shown in replies.",
    },
    {
        "id": "doc-006",
        "title": "Travel policy",
        "source": "finance/travel-policy.md",
        "body": "Economy class is the default for flights under six hours. "
                "Hotel bookings use the approved vendor list.",
    },
]


def seed(store: Store) -> None:
    """Load the demo documents once. Existing documents are left alone."""
    if store.list("document"):
        return
    for doc in DOCUMENTS:
        store.put("document", dict(doc))
