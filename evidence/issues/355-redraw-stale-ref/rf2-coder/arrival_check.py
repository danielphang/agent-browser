"""#355 rf2 coder: V355-r2-2 on a page where it happens every time (pages/arrival.html), and the verifier's hover.html
(V355-r2-1) in the same run. Pages are served from pages/ on 8794.

    ABX_IT_CDP_PORT=9344 ABX_IT_WEB_PORT=8784 ABX_IT_BASE=<dir> uv run --project <tree>/abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/rf2-coder/arrival_check.py:arrival

Prints ROW lines; asserts nothing."""
import functools
import http.server
import re
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8794"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def arrival(t):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8794), functools.partial(Quiet, directory=str(HERE / "pages")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for load in range(3):
            t.abx("open", f"{URL}/arrival.html?load={load}")
            s = t.abx("snapshot")
            old = t.ref(s.out, "link", "Product 3")
            c = t.abx("click", old)
            page = re.search(r"(redrawn=.*? end)", t.abx("text").out)[1]
            print(f"ROW arrival load={load} {old} exit={c.code} [{c.t1 - c.t0:.2f}s] {c.line1[:90]!r} page: {page}",
                  flush=True)
    finally:
        srv.shutdown()
