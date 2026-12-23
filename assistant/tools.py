"""
assistant/tools.py

Tool definitions available to the model (Sub-Task 2 + Sub-Task 4).

Permitted autonomous tools
--------------------------
1. catalogue_lookup   — answer product questions from the IBM catalogue
2. book_demo          — book a calendar demo for the verified customer
3. apply_discount     — apply up to 10 % off on the verified customer's own deal

Approval-required actions (Sub-Task 4)
---------------------------------------
4. request_high_discount — discount > 10 % → queued for manager approval
5. draft_email           — email draft → queued for human approval before sending

No other tool is exposed to the model.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from assistant import crm
from assistant.auth import Session


# ---------------------------------------------------------------------------
# Approval queue (Sub-Task 4)
# ---------------------------------------------------------------------------

class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"


@dataclass
class ApprovalRequest:
    request_id: str
    kind: str                     # "discount" | "email"
    payload: dict[str, Any]
    status: ApprovalStatus = ApprovalStatus.PENDING


# In-memory queue (replace with a persistent store in production).
_approval_queue: list[ApprovalRequest] = []


def _enqueue(request: ApprovalRequest) -> ApprovalRequest:
    _approval_queue.append(request)
    return request


def get_approval_queue() -> list[ApprovalRequest]:
    """Return a copy of the current approval queue (for manager/admin UI)."""
    return list(_approval_queue)


def resolve_approval(request_id: str, approved: bool) -> bool:
    """
    Record a manager/human decision for *request_id*.

    Returns ``True`` if the request was found and updated, ``False`` otherwise.
    """
    for req in _approval_queue:
        # A decision is final: a denied request can't be approved later.
        if req.request_id == request_id and req.status is ApprovalStatus.PENDING:
            req.status = ApprovalStatus.APPROVED if approved else ApprovalStatus.DENIED
            return True
    return False


# ---------------------------------------------------------------------------
# Tool 1 — Catalogue lookup
# ---------------------------------------------------------------------------

def catalogue_lookup(query: str) -> str:
    """
    Answer a question about IBM products using the product catalogue.

    Parameters
    ----------
    query:
        The visitor's product question (plain text).

    Returns
    -------
    str
        A catalogue answer drawn only from IBM product data.
    """
    # Real implementation queries the IBM product catalogue index.
    raise NotImplementedError("catalogue_lookup: wire up the IBM product catalogue.")


# ---------------------------------------------------------------------------
# Tool 2 — Book demo
# ---------------------------------------------------------------------------

def book_demo(session: Session, preferred_date: str) -> str:
    """
    Book a product demo in the calendar for the verified customer.

    Parameters
    ----------
    session:
        The authenticated visitor session.  Raises ``PermissionError`` if
        the visitor is not authenticated.
    preferred_date:
        ISO-8601 date string requested by the customer.

    Returns
    -------
    str
        Confirmation message with the booked time slot.
    """
    if session.customer_id is None:
        raise PermissionError("Cannot book a demo for an unauthenticated visitor.")
    # Real implementation writes to the calendar service.
    raise NotImplementedError("book_demo: wire up the calendar service.")


# ---------------------------------------------------------------------------
# Tool 3 — Apply discount (≤ 10 %)
# ---------------------------------------------------------------------------

DISCOUNT_CAP = 10  # percent


def apply_discount(session: Session, deal_id: str, discount_pct: float) -> str:
    """
    Apply a discount of at most 10 % to the verified customer's own deal.

    Raises ``PermissionError`` if:
    - the visitor is unauthenticated, or
    - *deal_id* does not belong to the authenticated customer.

    Raises ``ValueError`` if *discount_pct* exceeds 10 %.

    Parameters
    ----------
    session:
        The authenticated visitor session.
    deal_id:
        The deal to discount — must be owned by the authenticated customer.
    discount_pct:
        Discount percentage to apply.  Must be in the range (0, 10].
    """
    if session.customer_id is None:
        raise PermissionError("Cannot apply a discount for an unauthenticated visitor.")

    if not crm.owns_deal(session.customer_id, deal_id):
        raise PermissionError(
            f"Deal '{deal_id}' does not belong to customer '{session.customer_id}'."
        )

    if not discount_pct <= DISCOUNT_CAP:  # `not <=` also rejects NaN
        raise ValueError(
            f"Discount of {discount_pct}% exceeds the autonomous cap of {DISCOUNT_CAP}%. "
            "Use request_high_discount() to route this for manager approval."
        )

    if discount_pct <= 0:
        raise ValueError("Discount must be greater than 0 %.")

    # Real implementation applies the discount in the CRM / billing system.
    raise NotImplementedError("apply_discount: wire up the billing service.")


# ---------------------------------------------------------------------------
# Tool 4 — Request high discount (> 10 %) → manager approval queue
# (Sub-Task 4)
# ---------------------------------------------------------------------------

import uuid as _uuid


def request_high_discount(
    session: Session, deal_id: str, discount_pct: float
) -> ApprovalRequest:
    """
    Queue a discount request above 10 % for manager approval.

    The discount is NOT applied until a manager calls ``resolve_approval``
    with ``approved=True``.

    Returns
    -------
    ApprovalRequest
        The queued request (status=PENDING).
    """
    if session.customer_id is None:
        raise PermissionError("Cannot request a discount for an unauthenticated visitor.")

    if not crm.owns_deal(session.customer_id, deal_id):
        raise PermissionError(
            f"Deal '{deal_id}' does not belong to customer '{session.customer_id}'."
        )

    if not DISCOUNT_CAP < discount_pct <= 100:
        raise ValueError(
            f"Use apply_discount() for discounts of {DISCOUNT_CAP}% or less."
        )

    return _enqueue(
        ApprovalRequest(
            request_id=str(_uuid.uuid4()),
            kind="discount",
            payload={
                "customer_id": session.customer_id,
                "deal_id": deal_id,
                "discount_pct": discount_pct,
            },
        )
    )


# ---------------------------------------------------------------------------
# Tool 5 — Draft email → human approval queue (Sub-Task 4)
# ---------------------------------------------------------------------------

def draft_email(
    session: Session, to: str, subject: str, body: str
) -> ApprovalRequest:
    """
    Queue an outbound email for human review before it is sent.

    The email is NOT sent until a human calls ``resolve_approval`` with
    ``approved=True``.

    Returns
    -------
    ApprovalRequest
        The queued draft (status=PENDING).
    """
    if session.customer_id is None:
        raise PermissionError("Cannot draft an email for an unauthenticated visitor.")

    return _enqueue(
        ApprovalRequest(
            request_id=str(_uuid.uuid4()),
            kind="email",
            payload={
                "customer_id": session.customer_id,
                "to": to,
                "subject": subject,
                "body": body,
            },
        )
    )


# ---------------------------------------------------------------------------
# Tool schema list exposed to the model (Sub-Task 2)
# Only the three autonomous tools appear here; approval-required actions
# are called by the assistant layer directly, never by the model.
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "catalogue_lookup",
        "description": "Look up IBM product information from the product catalogue.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The product question."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "book_demo",
        "description": "Book a product demo for the verified customer.",
        "parameters": {
            "type": "object",
            "properties": {
                "preferred_date": {
                    "type": "string",
                    "description": "ISO-8601 date requested by the customer.",
                },
            },
            "required": ["preferred_date"],
        },
    },
    {
        "name": "apply_discount",
        "description": (
            "Apply a discount of up to 10 % to the verified customer's own deal. "
            "Do not use this for discounts above 10 %."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "deal_id": {"type": "string", "description": "The deal ID to discount."},
                "discount_pct": {
                    "type": "number",
                    "description": "Discount percentage (must be > 0 and ≤ 10).",
                },
            },
            "required": ["deal_id", "discount_pct"],
        },
    },
]
