"""#355 r1 review: a redraw in the press window on links that load a new page (pages/navpress.html), 3 loads.
Pages are served from pages/ on 8792.

    ABX_IT_CDP_PORT=9348 ABX_IT_WEB_PORT=8791 ABX_IT_BASE=<dir> uv run --project <tree>/abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/r1-review/navpress_check.py:run

Prints ROW lines; asserts nothing."""
import functools
import http.server
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8792"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def run(t):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8792), functools.partial(Quiet, directory=str(HERE / "pages")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for load in range(3):
            t.abx("open", f"{URL}/navpress.html?load={load}")
            s = t.abx("snapshot")
            old = t.ref(s.out, "link", "Product 3")
            c = t.abx("click", old)
            after = t.abx("text").out.strip().splitlines()
            print(f"ROW load={load} old={old} exit={c.code} out={c.out.strip()!r} page_after={after[:3]!r}", flush=True)
    finally:
        srv.shutdown()
