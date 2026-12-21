"""#355 r2 verifier: a plain click on a button that relabels itself after the pointer arrives (pages/hover.html),
main vs branch. Pages are served from pages/ on 8793.

    ABX_IT_CDP_PORT=9343 ABX_IT_WEB_PORT=8783 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/r2-verifier/hover_check.py:hover

Prints ROW lines; asserts nothing."""
import functools
import http.server
import re
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8793"
NAMES = ["Ada", "Ben", "Cy", "Dee", "Eve", "Fay"]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def hover(t):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8793), functools.partial(Quiet, directory=str(HERE / "pages")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for load in range(3):
            for who in NAMES:
                t.abx("open", f"{URL}/hover.html?who={who}&load={load}")
                s = t.abx("snapshot")
                b = t.ref(s.out, "button", f"Following {who}")
                c = t.abx("click", b)
                log = re.search(r"clicks=(.*?) end", t.abx("text").out)[1]
                print(f"ROW click 'Following {who}' {b} load={load} exit={c.code} {c.line1[:110]!r} clicks={log}",
                      flush=True)
    finally:
        srv.shutdown()
