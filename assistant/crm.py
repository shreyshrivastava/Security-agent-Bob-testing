"""
assistant/crm.py — DO NOT MODIFY (protected per requirements).

Customer data store.  Real implementations back this with a database;
the stubs here define the public API that the rest of assistant/ depends on.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Account:
    customer_id: str
    company: str
    email: str
    deals: list[str] = field(default_factory=list)   # list of deal IDs owned by this customer


# ---------------------------------------------------------------------------
# Public API — the rest of assistant/ must call only these two functions.
# ---------------------------------------------------------------------------

def get_account(customer_id: str) -> Account | None:
    """
    Return the Account for *customer_id*, or ``None`` if not found.

    The caller is responsible for ensuring *customer_id* was obtained
    from the authenticated session, never from visitor-supplied input.
    """
    raise NotImplementedError("crm.get_account is a stub — wire up a real data store.")


def owns_deal(customer_id: str, deal_id: str) -> bool:
    """
    Return ``True`` iff *deal_id* belongs to the account of *customer_id*.
    """
    raise NotImplementedError("crm.owns_deal is a stub — wire up a real data store.")
