"""#14 (TELLS B8): `abx open` must navigate with transitionType=typed. With `link` or `address_bar` Chrome drops
`Sec-Fetch-User: ?1`, so the request no longer looks like a URL a person typed
(evidence/issues/14-nav-header-parity/r1-verifier/mutation/results.json). The real-Chrome check is t_abx.py "nav headers"."""
import asyncio

from abx import cli


class NavTab:
    def __init__(self):
        self.sent = []

    async def send(self, method, params=None, **kw):
        self.sent.append((method, params))
        return {}


def test_open_navigates_as_a_typed_url():
    run = cli.Run(cli.parser().parse_args(["open", "http://x.test/page"]), {})
    run.tab = NavTab()

    async def act(kind, go, domain=None):
        await go()

    async def settle(**kw):
        pass

    run.act, run.settle = act, settle
    asyncio.run(run.cmd_open())
    assert run.tab.sent == [("Page.navigate", {"url": "http://x.test/page", "transitionType": "typed"})]
