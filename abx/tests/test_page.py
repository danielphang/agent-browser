"""#108: Tab.call fails closed when the function throws in the page, like Tab.eval. Fakes stand in for Chrome."""
import asyncio

import pytest

from abx.cdp import CDPError
from abx.page import Tab

THROWN = {"result": {"type": "object", "subtype": "error"},
          "exceptionDetails": {"text": "Uncaught", "exception": {
              "description": "TypeError: this.getBoundingClientRect is not a function"}}}


class FakeCDP:
    """Resolves any node, and answers every Runtime.callFunctionOn with `reply`."""

    def __init__(self, reply):
        self.reply, self.sent = reply, []

    async def send(self, method, params=None, **kw):
        self.sent.append(method)
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": "O1"}}
        if method == "Runtime.callFunctionOn":
            return self.reply
        raise AssertionError(f"unexpected {method}")


def test_call_raises_when_the_function_throws():
    tab = Tab(FakeCDP(THROWN), "T", "S")
    with pytest.raises(CDPError, match="getBoundingClientRect"):
        asyncio.run(tab.call(5, "function () { return this.getBoundingClientRect(); }"))


def test_call_returns_the_value_otherwise():
    tab = Tab(FakeCDP({"result": {"type": "string", "value": "hidden"}}), "T", "S")
    assert asyncio.run(tab.call(5, "function () { return 'hidden'; }")) == "hidden"


def test_click_refuses_when_the_visibility_check_throws():
    """STYLE_JS throwing must not read as 'may be clicked': no pointer event is sent."""
    cdp = FakeCDP(THROWN)
    tab = Tab(cdp, "T", "S")
    with pytest.raises(CDPError):
        asyncio.run(tab.click_node(5))
    assert "Input.dispatchMouseEvent" not in cdp.sent
    assert cdp.sent.count("Runtime.callFunctionOn") == 1, "refused at the first check, before any measuring"
