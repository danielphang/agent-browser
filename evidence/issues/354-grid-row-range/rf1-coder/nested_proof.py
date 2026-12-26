"""rf1 coder proof for V354-1 (#354): the r1 verifier's edge pages through the real abx CLI, after the fix.

    ABX_IT_CDP_PORT=9344 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=<dir> PROOF_OUT=<jsonl> \
      uv run --project abx python <r1-coder>/flake34/run_check.py <worktree> <this file>:proof

Serves r1-verifier/www on 127.0.0.1:8790 and runs `abx open` and `abx snapshot` on nested.html, kinds.html and
framed.html, the pages the verifier's step 4 ran before the fix (r1-verifier/proof-branch/results.jsonl). The oracle for
nested.html is the page's own DOM, read by this harness in the main world (test code, not abx): for each element with
aria-rowcount, the aria-rowindex values whose nearest element with aria-rowcount is that one."""
import functools
import http.server
import json
import os
import re
import threading
from pathlib import Path

WWW = Path(__file__).resolve().parents[1] / "r1-verifier" / "www"
EDGE_PORT = 8790
ORACLE = """JSON.stringify([...document.querySelectorAll('[aria-rowcount]')].map(g => [g.getAttribute('aria-label'),
  g.getAttribute('aria-rowcount'),
  [...g.querySelectorAll('[aria-rowindex]')].filter(r => r.closest('[aria-rowcount]') === g)
    .map(r => r.getAttribute('aria-rowindex'))]))"""


def grid_lines(out):
    return [ln for ln in out.splitlines() if re.match(r'\s*- (grid|treegrid|table) "', ln)]


def proof(t):
    out = open(os.environ["PROOF_OUT"], "w")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WWW))
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", EDGE_PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for pg in ("nested.html", "kinds.html", "framed.html"):
            o = t.abx("open", f"http://127.0.0.1:{EDGE_PORT}/{pg}")
            s = t.abx("snapshot")
            row = {"step": pg, "exits": [o.code, s.code], "grid": grid_lines(s.out), "snapshot": s.out, "stderr": s.err}
            if pg == "nested.html":
                row["dom"] = json.loads(t.cdp_main_world_eval(pg, ORACLE)["result"]["result"]["value"])
            out.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)
    finally:
        srv.shutdown()
        out.close()
