"""Run `abx <args>` in-process and append every CDP method it sends (CDP.post is the one path out) to $ABX_TRACE as
one JSON line: {"argv": [...], "methods": [[method, params-summary], ...]}. Used by proof.py to show what `forward`
sends to Chrome, on main's code and the branch's alike."""
import atexit, json, os, sys

from abx import cdp, cli

sent = []
_post = cdp.CDP.post


async def post(self, method, params=None, *, session_id=None):
    p = params or {}
    sent.append([method, {k: str(p[k])[:60] for k in ("entryId", "url", "expression", "enabled") if k in p}])
    return await _post(self, method, params, session_id=session_id)


cdp.CDP.post = post
atexit.register(lambda: open(os.environ["ABX_TRACE"], "a").write(json.dumps({"argv": sys.argv[1:], "methods": sent}) + "\n"))
cli.main(sys.argv[1:])
