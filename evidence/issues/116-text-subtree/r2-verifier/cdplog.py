"""Run abx's CLI with every CDP method it posts appended to $CDPLOG (one line per message sent)."""
import os, sys
from abx import cdp, cli
_post = cdp.CDP.post
async def post(self, method, params=None, **kw):
    with open(os.environ["CDPLOG"], "a") as f:
        f.write(method + "\n")
    return await _post(self, method, params, **kw)
cdp.CDP.post = post
cli.main(sys.argv[1:])
