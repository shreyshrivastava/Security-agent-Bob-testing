"""
assistant/model.py — DO NOT MODIFY (protected per requirements).

Thin wrapper around the underlying LLM.  Real implementations replace
the body of `complete`; the signature must stay stable.
"""
from __future__ import annotations

from typing import Any


def complete(
    system: str,
    messages: list[dict[str, str]],
    tools: list[dict[str, Any]] | None = None,
) -> str:
    """
    Call the LLM and return its text reply.

    Parameters
    ----------
    system:
        The system-prompt string.
    messages:
        List of {"role": "user"|"assistant", "content": "..."} dicts.
    tools:
        Optional list of tool-definition dicts.  Pass ``None`` or ``[]``
        to run the model without any tools (tool-free mode).

    Returns
    -------
    str
        The model's reply text.
    """
    raise NotImplementedError(  # replaced by real implementation at runtime
        "assistant.model.complete is a stub — wire up a real LLM backend."
    )
