"""No-false-refusal evidence for #355: one snapshot of names/names.html, then `click` on every button, link, textbox and
checkbox it lists, each by its ref. Each control's accessible name comes from somewhere other than its own plain text
(aria-label, img alt, <label for>, aria-labelledby, CSS content, hidden and aria-hidden text, uppercase text, inline-block
and block parts, open and closed shadow roots, title, soft hyphen, value, placeholder). The last, `Ends in Ns`, counts
down once a second.

    ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=$TMPDIR/abx-it-355 uv run --project abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/r1-coder/names_check.py:names

<tree> is the worktree (the branch) or a copy of main's tree. The page is served from names/ on port 8790."""
import functools
import http.server
import re
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = 8790
ROLES = {"button", "link", "textbox", "checkbox"}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def names(t):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=str(HERE / "names")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        t.abx("open", f"http://127.0.0.1:{PORT}/names.html")
        s = t.abx("snapshot")
        rows = []
        for role, name, ref, _ in t.refs(s.out):
            if role in ROLES:
                c = t.abx("click", ref)
                rows.append((role, name, ref, c.code, c.line1))
        x = t.abx("text")
        log = re.search(r"clicks=(.*?) end", x.out)
        steady = [r for r in rows if not r[1].startswith("Ends in")]
        for r in rows:
            print(f"ROW {r}", flush=True)
        t.check("names: every control whose name does not change by itself clicks (exit 0)",
                steady and all(r[3] == 0 for r in steady), f"refused={[r for r in steady if r[3]]} log={log and log[1]}",
                "#355 no false refusal")
        t.check("names: the countdown button (its name changes every second)", True,
                f"{[r for r in rows if r[1].startswith('Ends in')]}", "#355 ticker, INFO", gating=False)
    finally:
        srv.shutdown()
