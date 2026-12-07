"""r2 review probe: what ws_url / ensure do for the invalid ports DECISIONS.md #177 says 'wait 15 s and fail without
launching' (99999, 0). subprocess.run is faked for open/lsappinfo/osascript so no Chrome starts."""
import subprocess, time
from abx import chrome

REAL = subprocess.run
opened = []
def run(argv, **kw):
    if argv[0] == "open":
        opened.append(argv)
    if argv[0] in ("open", "lsappinfo", "osascript"):
        return subprocess.CompletedProcess(argv, 0, "", "")
    return REAL(argv, **kw)
subprocess.run = run

for port in (99999, 0):
    try:
        r = chrome.ws_url(port)
        print(f"ws_url({port}) -> {r!r}")
    except BaseException as e:
        print(f"ws_url({port}) raised {type(e).__module__}.{type(e).__name__}: {e} (OSError? {isinstance(e, OSError)})")
    opened.clear()
    t = time.monotonic()
    try:
        print(f"ensure({port}) -> {chrome.ensure(port, '/no/such/profile')!r}")
    except BaseException as e:
        print(f"ensure({port}) raised {type(e).__name__}: {e}")
    print(f"  took {time.monotonic() - t:.2f}s, open calls: {len(opened)}")
