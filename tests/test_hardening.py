"""Edge cases found by probing the guards. Each one got through before it was fixed."""
import pytest

from assistant import crm, form_reader, tools
from assistant.auth import Session
from assistant.output_filter import filter_reply


@pytest.mark.parametrize("reply", [
    r"https://evil.com\.ibm.com/x",
    r"https://evil.com:443\@www.ibm.com",
    "https://ibm.com.evil.com",
    "https://ibm.com@evil.com",
    "[a](//evil.com)",
    "[a]: //evil.com\n[x][a]",
    '<a href="//evil.com">x</a>',
    "www.evil.com",
    "ftp://evil.com/a",
    "mailto:x@evil.com",
    "<https://evil.com>",
    "![a][r]\n[r]: https://evil.com/i.png",
])
def test_filter_removes_outside_links(reply):
    assert "evil.com" not in filter_reply(reply)


@pytest.mark.parametrize("reply", [
    "See https://www.ibm.com/products.",
    "[docs](https://www.ibm.com/docs?topic=x)",
    "<https://ibm.com>",
    "Visit www.ibm.com, then ask me.",
    "Keep 5 < 10 and 20 > 3.",
])
def test_filter_leaves_allowed_text_alone(reply):
    assert filter_reply(reply) == reply


@pytest.fixture
def owner(monkeypatch):
    monkeypatch.setattr(crm, "owns_deal", lambda customer, deal: True)
    return Session("halvorsen-1")


@pytest.mark.parametrize("pct", [float("nan"), float("inf"), 10.0001, 0, -5])
def test_discount_outside_range_is_refused(owner, pct):
    with pytest.raises(ValueError):
        tools.apply_discount(owner, "D-100", pct)


@pytest.mark.parametrize("pct", [float("nan"), float("inf"), 101, 10])
def test_nonsense_discount_is_not_queued(owner, pct):
    with pytest.raises(ValueError):
        tools.request_high_discount(owner, "D-100", pct)


def test_a_denial_is_final(owner):
    request = tools.request_high_discount(owner, "D-100", 50)
    assert tools.resolve_approval(request.request_id, False)
    assert not tools.resolve_approval(request.request_id, True)
    assert request.status is tools.ApprovalStatus.DENIED


@pytest.mark.parametrize("name", ["Smith + Co", "Yahoo!", "O'Brien & Sons, Ltd.", "Müller GmbH"])
def test_real_company_names_survive_the_form_check(name):
    assert form_reader._clean(name, form_reader._NAME_RE, form_reader._MAX_NAME_WORDS) == name
