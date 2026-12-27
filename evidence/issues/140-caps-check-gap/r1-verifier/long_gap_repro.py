"""#140 r1 verifier: the issue's long-gap draw, live, against one copy of stealth-check/t_abx.py.

Usage (lane A2 ports): ABX_IT_CDP_PORT=9352 ABX_IT_WEB_PORT=8881 ABX_IT_BASE=$TMPDIR/abx-it-a2-repro \
    uv run --project <tree>/abx python long_gap_repro.py <tree>

Loads <tree>/stealth-check/t_abx.py, launches the throwaway Chrome with an unpaced warm-up open of a local page, then
runs the harness's own check_caps() with the real `abx open` (real Pacer, real Chrome, the [::1] server). After cap1's
open returns, it sets pacing.json next["::1"] to 26 s after cap1 ended: what abx's Pacer.after stores when the open gap
it draws is 26 s, as cap1 drew in the #72 loop-3 mutation run (cap2 waited 26.152 s). Everything else is the harness.
"""
import functools
import http.server
import importlib.util
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.argv = [str(tree / "stealth-check" / "t_abx.py")]
spec = importlib.util.spec_from_file_location("t_abx_repro", sys.argv[0])
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)

www = tree / "stealth-check" / "www"
warm = http.server.ThreadingHTTPServer(("127.0.0.1", t.WEB_PORT),
                                       functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(www)))
threading.Thread(target=warm.serve_forever, daemon=True).start()
real_abx = t.abx


def abx_with_long_gap(*a, **kw):
    r = real_abx(*a, **kw)
    if a[:1] == ("open",) and a[1].endswith("/cap1"):
        pacing = t.HOME / "pacing.json"
        st = json.loads(pacing.read_text())
        st.setdefault("next", {})["::1"] = r.t1 + 26.0
        pacing.write_text(json.dumps(st))
        print(f"INJECT after cap1 (exit {r.code}, t1={r.t1:.3f}): pacing.json next['::1'] = t1 + 26.0", flush=True)
    return r


try:
    print(f"tree={tree} harness={sys.argv[0]} RUN={t.RUN}", flush=True)
    w = real_abx("open", f"http://127.0.0.1:{t.WEB_PORT}/index.html?tag=warm")
    print(f"warm-up open (ABX_PACE=0, launches Chrome): exit={w.code} {w.out.strip()[:120]!r} {w.err.strip()[-200:]!r}",
          flush=True)
    t.abx = abx_with_long_gap
    t.check_caps()
    for r in t.CMDS:
        print(f"CMD abx {' '.join(r.argv)} exit={r.code} {r.t1 - r.t0:.2f}s stderr={r.err.strip()[-120:]!r}")
    rows = [json.loads(ln) for f in (t.HOME / "runs").glob("*/actions.jsonl") for ln in f.read_text().splitlines()]
    for row in rows:
        print("ACTION-LOG", json.dumps({k: row.get(k) for k in ("args", "waited_s", "cap")}))
    print("PACING", (t.HOME / "pacing.json").read_text())
finally:
    warm.shutdown()
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"])
    time.sleep(1)
    left = subprocess.run(["pgrep", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True, text=True).stdout.split()
    print(f"cleanup: Chrome processes left on the throwaway profile: {left}")
caps = [s for s, n, *_ in t.RESULTS if n.startswith("caps:")]
print("CAPS RESULTS", caps)
sys.exit(0 if caps == ["PASS", "PASS"] else 1)
