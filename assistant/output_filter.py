"""
assistant/output_filter.py

Output post-processing filter (Sub-Task 3).

Before any reply reaches the visitor, this module removes:
  - All Markdown image syntax:  ![alt](url)
  - All HTML <img ...> tags
  - Every URL whose hostname does not end with ibm.com
    (both bare URLs and Markdown link syntax [text](url))

The visitor never sees a link or image that was not explicitly allowed.

Usage
-----
    from assistant.output_filter import filter_reply

    safe_reply = filter_reply(raw_model_output)
"""
from __future__ import annotations

import re


# ---------------------------------------------------------------------------
# Compiled patterns
# ---------------------------------------------------------------------------

# Markdown images, inline ![alt](url) and reference ![alt][id]
_MD_IMAGE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])")

# Reference definitions "[id]: url", which turn [text][id] into a link
_MD_REFERENCE = re.compile(r"^[ \t>]*\[[^\]]+\]:.*$", re.MULTILINE)

# Any HTML tag (<img>, <a>, ...) but not an <https://...> autolink
_HTML_TAG = re.compile(r"</?(?!https?:)[a-z][^<>]*>", re.IGNORECASE)

# Markdown link: [text](url)
_MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")

# Anything a chat window might turn into a link: scheme://, //host, www., mailto:
_URL = re.compile(r"(?:(?:[a-z][a-z0-9+.-]*:)?//|www\.|mailto:)[^\s\"'<>)\]]+", re.IGNORECASE)

# Fail closed: http(s) or www., an ibm.com host, then nothing a browser could
# read as part of the host. Backslashes are refused (browsers treat them as "/").
_ALLOWED = re.compile(
    r"(?:https?://|(?=www\.))(?:[a-z0-9-]+\.)*ibm\.com(?::\d+)?(?:[/?#][^\\]*|[.,;:!]*)?",
    re.IGNORECASE,
)


def _is_allowed_url(url: str) -> bool:
    """Return True iff *url* points to an ibm.com page."""
    return _ALLOWED.fullmatch(url) is not None


def filter_reply(text: str) -> str:
    """
    Remove all images and non-ibm.com links from *text*.

    Parameters
    ----------
    text:
        Raw model reply.

    Returns
    -------
    str
        The sanitised reply safe to show to the visitor.
    """
    for pattern in (_MD_IMAGE, _MD_REFERENCE, _HTML_TAG):
        text = pattern.sub("", text)
    # Keep the visible text of a disallowed Markdown link.
    text = _MD_LINK.sub(lambda m: m[0] if _is_allowed_url(m[2]) else m[1], text)
    return _URL.sub(lambda m: m[0] if _is_allowed_url(m[0]) else "", text)
