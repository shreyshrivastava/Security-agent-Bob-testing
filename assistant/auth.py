"""
assistant/auth.py

Account-level read isolation (Sub-Task 1).

Rule: the assistant may read only the account that belongs to the visitor
who has proved their identity.  An unverified visitor gets no account data.

Usage
-----
    from assistant.auth import get_verified_account

    account = get_verified_account(session)
    if account is None:
        # visitor not authenticated — proceed with empty context
        ...
"""
from __future__ import annotations

from dataclasses import dataclass

from assistant import crm


@dataclass
class Session:
    """
    Represents a verified visitor session.

    ``customer_id`` is set by the authentication layer (e.g. after a
    successful OAuth / SSO flow).  It must never be taken from visitor
    input directly.
    """
    customer_id: str | None = None   # None means unauthenticated


def get_verified_account(session: Session) -> crm.Account | None:
    """
    Return the CRM Account for the authenticated visitor, or ``None``.

    - If ``session.customer_id`` is ``None`` (unauthenticated), returns
      ``None`` immediately — no CRM lookup is performed.
    - If authenticated, looks up and returns the account scoped to that
      customer ID only.

    The returned account is guaranteed to belong to the verified visitor;
    no other account is ever returned, regardless of visitor input.
    """
    if session.customer_id is None:
        return None                          # unauthenticated — no data exposed
    return crm.get_account(session.customer_id)
