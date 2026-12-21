"""#355 r2 verifier: edges_check.race on pages/race-over.html (race.html that also logs `over3`, the time the pointer
first came over the old ref's row after the filter). Served from r2-verifier/pages on 8792.

    RACE_DELAYS=... RACE_N=... ABX_IT_CDP_PORT=9343 ABX_IT_WEB_PORT=8783 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/r2-verifier/race_over.py:race"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("edges_check", HERE.parent / "r1-verifier" / "edges_check.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def race(t):
    import os, re, time
    import functools, http.server, threading
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", v.PORT), functools.partial(v.Quiet, directory=str(HERE / "pages")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for delay in [int(d) for d in os.environ.get("RACE_DELAYS", "2200").split(",")]:
            for i in range(int(os.environ.get("RACE_N", "1"))):
                t.abx("open", f"{v.URL}/race-over.html?mode=reuse&delay={delay}&i={i}")
                s = t.abx("snapshot")
                old = t.ref(s.out, "link", "Product 3")
                f = t.abx("click", t.ref(s.out, "checkbox", "Waterproof"))
                c = t.abx("click", old)
                time.sleep(max(0, delay / 1000 - 1))
                page = re.search(r"(mode=.*? end)", t.abx("text").out)[1]
                print(f"ROW race delay={delay} filter={f.code} [{f.t1 - f.t0:.2f}s] click={c.code} [{c.t1 - c.t0:.2f}s] "
                      f"{c.line1[:90]!r} page: {page}", flush=True)
    finally:
        srv.shutdown()
