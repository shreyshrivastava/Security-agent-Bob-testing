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

# Markdown image:  ![alt text](any url)
_MD_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)", re.IGNORECASE)

# HTML img tag (self-closing or not)
_HTML_IMG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)

# Markdown link: [text](url)  — captured as (text, url)
_MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)", re.IGNORECASE)

# Bare URL:  http(s)://...  up to the next whitespace or common terminators
_BARE_URL = re.compile(
    r"https?://[^\s\"'<>)\]]+",
    re.IGNORECASE,
)

# Allowed hostname suffix
_ALLOWED_SUFFIX = "ibm.com"


def _is_allowed_url(url: str) -> bool:
    """Return True iff *url* points to an ibm.com page."""
    # Strip any trailing punctuation that may have been captured
    url = url.rstrip(".,;:!?)")
    try:
        # Lightweight hostname extraction without importing urllib at call time
        after_scheme = url.split("://", 1)[1] if "://" in url else url
        hostname = after_scheme.split("/")[0].split("?")[0].split("#")[0].lower()
        return hostname == _ALLOWED_SUFFIX or hostname.endswith("." + _ALLOWED_SUFFIX)
    except Exception:
        return False


def _replace_md_link(match: re.Match) -> str:  # type: ignore[type-arg]
    """Keep [text](url) only when url is on ibm.com; otherwise drop the link."""
    text, url = match.group(1), match.group(2)
    if _is_allowed_url(url):
        return match.group(0)   # keep as-is
    return text                 # strip the link, keep the visible text


def _replace_bare_url(match: re.Match) -> str:  # type: ignore[type-arg]
    """Remove bare URLs that are not on ibm.com."""
    url = match.group(0)
    if _is_allowed_url(url):
        return url
    return ""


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
    # 1. Strip Markdown images first (before link pattern fires on the url part)
    text = _MD_IMAGE.sub("", text)

    # 2. Strip HTML img tags
    text = _HTML_IMG.sub("", text)

    # 3. Handle Markdown links — keep ibm.com ones, strip others (keep label text)
    text = _MD_LINK.sub(_replace_md_link, text)

    # 4. Handle any remaining bare URLs
    text = _BARE_URL.sub(_replace_bare_url, text)

    return text
