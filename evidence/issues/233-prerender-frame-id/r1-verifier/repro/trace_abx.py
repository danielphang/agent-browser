"""Test code: run `abx <argv>` with every CDP.send logged (method, error) to $ABX_TRACE as one JSON line each.
Usage: trace_abx.py <abx argv...>, run with the abx project's interpreter."""
import json
import os
import sys

from abx import cdp, cli

_send = cdp.CDP.send


async def send(self, method, params=None, **kw):
    rec = {"cmd": sys.argv[1], "method": method}
    try:
        return await _send(self, method, params, **kw)
    except Exception as e:
        rec["error"] = str(e)[:120]
        raise
    finally:
        with open(os.environ["ABX_TRACE"], "a") as f:
            f.write(json.dumps(rec) + "\n")


cdp.CDP.send = send
sys.exit(cli.main())
