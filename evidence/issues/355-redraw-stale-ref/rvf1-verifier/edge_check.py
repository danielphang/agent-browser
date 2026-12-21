"""#355 rvf1 verifier: the fix wave's new read in the hold (Tab.press `held`) on pages that act on the mousedown
itself: an alert (pages/mdalert.html) and a load of a new page (pages/mdnav.html), 3 loads each. Pages are served from
pages/ on 8793. Run the same way on the branch and on main and compare.

    ABX_IT_CDP_PORT=9342 ABX_IT_WEB_PORT=8794 ABX_IT_BASE=<dir> uv run --project <tree>/abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/rvf1-verifier/edge_check.py:run

Prints ROW lines; asserts nothing."""
import functools
import http.server
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8793"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def run(t):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8793), functools.partial(Quiet, directory=str(HERE / "pages")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for page, role in (("mdalert.html", "button"), ("mdnav.html", "link")):
            for load in range(3):
                t.abx("open", f"{URL}/{page}?load={load}")
                s = t.abx("snapshot")
                r = t.ref(s.out, role, "Go")
                t0 = time.monotonic()
                c = t.abx("click", r)
                secs = time.monotonic() - t0
                after = t.abx("text").out.strip().splitlines()
                print(f"ROW page={page} load={load} ref={r} exit={c.code} secs={secs:.1f} out={c.out.strip()!r} "
                      f"page_after={after[:3]!r}", flush=True)
    finally:
        srv.shutdown()
