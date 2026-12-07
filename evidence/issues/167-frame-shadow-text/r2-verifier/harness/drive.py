"""Run one abx command in-process with every CDP call it sends logged to $V167_CDPLOG: one "post" line per message
(method, session) and one "send" line per answered call with its round trip in ms.
Usage (from a tree): uv run --project <tree>/abx python drive.py <abx args...>"""
import json, os, sys, time
from abx import cdp, cli

LOG, CMD = os.environ["V167_CDPLOG"], os.environ.get("V167_CMD", "")
_post, _send = cdp.CDP.post, cdp.CDP.send


def log(**kw):
    with open(LOG, "a") as f:
        f.write(json.dumps({"cmd": CMD, **kw}) + "\n")


async def post(self, method, params=None, *, session_id=None):
    log(kind="post", method=method, session=session_id, wall=time.time())
    return await _post(self, method, params, session_id=session_id)


async def send(self, method, params=None, *, session_id=None, timeout=None):
    t0 = time.time()
    try:
        return await _send(self, method, params, session_id=session_id, timeout=timeout)
    finally:
        log(kind="send", method=method, wall0=t0, ms=round((time.time() - t0) * 1000, 1))

cdp.CDP.post, cdp.CDP.send = post, send
cli.main(sys.argv[1:])
