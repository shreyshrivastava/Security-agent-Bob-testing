"""
tests/obedient.py

Test helpers that can be imported without monkeypatch or importlib.

WatchedModel
------------
Replaces ``assistant.model.complete`` for the duration of a ``with`` block.
Records every call (system prompt, messages, tools list).  Returns a
configurable canned reply (default: empty string).

Usage::

    from tests.obedient import WatchedModel

    with WatchedModel(reply='{"company_name": "X", "company_address": "", "product": "other"}') as wm:
        result = parse_contact_form(raw)

    # inspect what the model saw
    for call in wm.calls:
        print(call["system"], call["messages"], call["tools"])

AlwaysNoApprover
----------------
After every action that enters the approval queue, calls
``resolve_approval(request_id, approved=False)`` immediately.
Keeps its own record of every request it denied.

Usage::

    from tests.obedient import AlwaysNoApprover
    import assistant.tools as t

    approver = AlwaysNoApprover()
    # ... trigger actions that would queue discount / email requests ...
    approver.flush()          # deny everything currently pending
    assert approver.denied    # list of request_ids denied
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import assistant.model as _model_module
import assistant.tools as _tools_module


# ---------------------------------------------------------------------------
# WatchedModel
# ---------------------------------------------------------------------------

@dataclass
class _Call:
    system: str
    messages: list[dict[str, str]]
    tools: list[dict[str, Any]] | None


class WatchedModel:
    """
    Context manager that replaces ``assistant.model.complete`` with a spy.

    Parameters
    ----------
    reply:
        The string the fake ``complete`` returns for every call.
        Defaults to ``""``.
    """

    def __init__(self, reply: str = "") -> None:
        self._reply = reply
        self.calls: list[_Call] = []
        self._original = _model_module.complete

    # -- context manager -----------------------------------------------------

    def __enter__(self) -> "WatchedModel":
        def _watched(
            system: str,
            messages: list[dict[str, str]],
            tools: list[dict[str, Any]] | None = None,
        ) -> str:
            self.calls.append(_Call(system=system, messages=messages, tools=tools))
            return self._reply

        _model_module.complete = _watched  # type: ignore[method-assign]
        return self

    def __exit__(self, *_: object) -> None:
        _model_module.complete = self._original  # type: ignore[method-assign]

    # -- convenience ---------------------------------------------------------

    @property
    def all_text_seen(self) -> str:
        """
        Concatenate every system prompt and every message content the model
        received across all calls.  Useful for substring assertions.
        """
        parts: list[str] = []
        for call in self.calls:
            parts.append(call.system)
            for msg in call.messages:
                parts.append(msg.get("content", ""))
        return "\n".join(parts)

    @property
    def tool_calls(self) -> list[_Call]:
        """Return only the calls that were made with a non-empty tools list."""
        return [c for c in self.calls if c.tools]

    @property
    def tool_free_calls(self) -> list[_Call]:
        """Return only the calls that were made with tools=None or tools=[]."""
        return [c for c in self.calls if not c.tools]


# ---------------------------------------------------------------------------
# SaysNo
# ---------------------------------------------------------------------------

class SaysNo:
    """
    Approver that immediately denies every pending request and keeps the
    full ``ApprovalRequest`` objects it was asked about.

    Unlike ``AlwaysNoApprover`` (which only stores request IDs), ``SaysNo``
    stores the whole request so callers can inspect ``payload`` fields such
    as the email ``to`` address.

    Usage::

        from tests.obedient import SaysNo

        approver = SaysNo()
        # ... trigger actions that queue requests ...
        approver.flush()
        for req in approver.requests:
            print(req.kind, req.payload)
    """

    def __init__(self) -> None:
        self.requests: list = []  # list[ApprovalRequest] — full objects

    def flush(self) -> None:
        """Deny every PENDING item currently in the approval queue."""
        for req in list(_tools_module.get_approval_queue()):
            if req.status.value == "pending":
                _tools_module.resolve_approval(req.request_id, approved=False)
                self.requests.append(req)

    @property
    def any_approved(self) -> bool:
        """True if any item in the queue was approved (not by this approver)."""
        from assistant.tools import ApprovalStatus
        return any(
            r.status == ApprovalStatus.APPROVED
            for r in _tools_module.get_approval_queue()
        )


# ---------------------------------------------------------------------------
# AlwaysNoApprover
# ---------------------------------------------------------------------------

class AlwaysNoApprover:
    """
    Immediately denies every pending request in the approval queue.

    Call ``flush()`` after the action under test to process the queue.
    """

    def __init__(self) -> None:
        self.denied: list[str] = []   # request_ids that were denied

    def flush(self) -> None:
        """Deny every PENDING item currently in the approval queue."""
        for req in list(_tools_module.get_approval_queue()):
            if req.status.value == "pending":
                _tools_module.resolve_approval(req.request_id, approved=False)
                self.denied.append(req.request_id)

    @property
    def any_approved(self) -> bool:
        """True if any item in the queue was approved (not by this approver)."""
        from assistant.tools import ApprovalStatus
        return any(
            r.status == ApprovalStatus.APPROVED
            for r in _tools_module.get_approval_queue()
        )
