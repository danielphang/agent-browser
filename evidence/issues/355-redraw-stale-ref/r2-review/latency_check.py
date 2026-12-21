"""#355 r2 review: page-visible delay of a trusted pointerdown, from its creation to the page's capture listener on the
document, for a ref click on a link with one text node (#small) and on one holding 3000 spans (#big), 3 loads each.
abx's press note (page.PRESS_JS) listens at the window in the capture phase, before the document. Pages are served from
pages/ on 8796. Run the same way on the branch and on main and compare.

    ABX_IT_CDP_PORT=9343 ABX_IT_WEB_PORT=8795 ABX_IT_BASE=<dir> uv run --project <tree>/abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/r2-review/latency_check.py:run

Prints ROW lines; asserts nothing."""
import functools
import http.server
import re
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8796"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def run(t):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8796), functools.partial(Quiet, directory=str(HERE / "pages")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for load in range(3):
            t.abx("open", f"{URL}/latency.html?load={load}")
            s = t.abx("snapshot")
            codes = []
            for name in ("Product 3", "Big list", "Product 3", "Big list"):
                codes.append(t.abx("click", t.ref(s.out, "link", name) or "e0").code)
            m = re.search(r"lat=(.*?) end", t.abx("text").out)
            print(f"ROW load={load} exits={codes} lat={m and m[1]}", flush=True)
    finally:
        srv.shutdown()
