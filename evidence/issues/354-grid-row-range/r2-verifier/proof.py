"""r2 verifier proof for #354 (r1-verifier/proof.py with nested2.html and a nested-grid oracle added), run through flake34-style run_check.py with t_abx's own server, Chrome and helpers:

    ABX_IT_CDP_PORT=9348 ABX_IT_WEB_PORT=8775 ABX_IT_BASE=<dir> PROOF_ABX=<abx project dir> PROOF_OUT=<jsonl> \
      uv run --project abx python <r1-coder>/flake34/run_check.py <worktree> <this file>:proof

PROOF_ABX picks the abx that runs (the branch's abx/ or main's, extracted with git archive); the pages are the same.
Every abx command is the real CLI (`uv run --project PROOF_ABX abx ...`). The oracle for the drawn rows is the page's
own DOM, read by this harness in the main world (test code, not abx): the aria-rowindex values inside #players.
Edge pages are served from r2-verifier/www on 127.0.0.1:8791."""
import functools
import http.server
import json
import os
import re
import threading
from itertools import groupby
from pathlib import Path

WWW = Path(__file__).resolve().parent / "www"
EDGE_PORT = 8791
NESTED = """JSON.stringify((() => { const out = [];
  const walk = (node, own) => { for (const c of [...(node.shadowRoot ? node.shadowRoot.children : []), ...node.children]) {
    if (c.hasAttribute('aria-rowcount')) { const g = [c.getAttribute('aria-label'), c.getAttribute('aria-rowcount'), []];
      out.push(g); walk(c, g[2]); continue; }
    if (own && c.hasAttribute('aria-rowindex')) own.push(+c.getAttribute('aria-rowindex'));
    walk(c, own); } };
  walk(document.documentElement, null); return out; })())"""
ORACLE = """JSON.stringify((() => { const g = document.getElementById('players');
  return {count: g.getAttribute('aria-rowcount'), scrollTop: g.scrollTop,
          idx: [...g.querySelectorAll('[aria-rowindex]')].map(e => +e.getAttribute('aria-rowindex'))}; })())"""


def runs(idx):
    idx = sorted(set(idx))
    out = []
    for _, g in groupby(enumerate(idx), lambda p: p[1] - p[0]):
        g = [v for _, v in g]
        out.append(f"{g[0]}-{g[-1]}" if len(g) > 1 else f"{g[0]}")
    return ", ".join(out)


def grid_lines(out):
    return [ln for ln in out.splitlines() if re.match(r'\s*- (grid|treegrid|table) "', ln)]


def proof(t):
    t.ABX = Path(os.environ["PROOF_ABX"])
    rows_out = open(os.environ["PROOF_OUT"], "w")

    def rec(**kw):
        rows_out.write(json.dumps(kw) + "\n")
        rows_out.flush()
        print(json.dumps(kw), flush=True)

    def cmd(*a):
        r = t.abx(*a)
        return r

    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WWW))
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", EDGE_PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    edge = f"http://127.0.0.1:{EDGE_PORT}"
    try:
        # 1. Done-when 1 and 2: three fresh loads of table.html; the oracle is the page's own DOM.
        for i in range(3):
            tag = f"v{i}"
            o = cmd("open", f"{t.BASE}/table.html?tag={tag}")
            s1 = cmd("snapshot")
            d1 = json.loads(t.cdp_main_world_eval(f"tag={tag}", ORACLE)["result"]["result"]["value"])
            cell = t.ref(s1.out, "gridcell", "1")
            hv = cmd("hover", cell or "e0")
            sc = cmd("scroll", "down", "1500")
            s2 = cmd("snapshot")
            d2 = json.loads(t.cdp_main_world_eval(f"tag={tag}", ORACLE)["result"]["result"]["value"])
            rec(step="table.html fresh load", tag=tag, exits=[o.code, s1.code, hv.code, sc.code, s2.code],
                hover_ref=cell, grid_before=grid_lines(s1.out), dom_before=runs(d1["idx"]),
                expected_before=f'rows {runs(d1["idx"])} of {d1["count"]}', grid_after=grid_lines(s2.out),
                dom_after=runs(d2["idx"]), expected_after=f'rows {runs(d2["idx"])} of {d2["count"]}',
                scrollTop_after=d2["scrollTop"], snapshot_before=s1.out, snapshot_after=s2.out)
        # 2. End of the grid: scroll far past the last row.
        sc = cmd("scroll", "down", "20000")
        s3 = cmd("snapshot")
        d3 = json.loads(t.cdp_main_world_eval("tag=v2", ORACLE)["result"]["result"]["value"])
        rec(step="table.html scrolled to the end", exits=[sc.code, s3.code], grid=grid_lines(s3.out),
            expected=f'rows {runs(d3["idx"])} of {d3["count"]}', scrollTop=d3["scrollTop"])
        # 3. text, and snapshot --find, on a fresh load.
        o = cmd("open", f"{t.BASE}/table.html?tag=text")
        tx = cmd("text")
        fd = cmd("snapshot", "--find", "Ada")
        al = cmd("snapshot", "--all")
        rec(step="table.html text, --find Ada, --all", exits=[o.code, tx.code, fd.code, al.code], text=tx.out,
            find=fd.out, all_grid=grid_lines(al.out), all_len=len(al.out))
        # 4. Edge pages.
        for pg in ("nested.html", "nested2.html", "kinds.html", "framed.html"):
            o = cmd("open", f"{edge}/{pg}")
            s = cmd("snapshot")
            dom = None
            if pg.startswith("nested"):
                dom = [f'{n} rows {runs(i)} of {c}' for n, c, i in
                       json.loads(t.cdp_main_world_eval(pg, NESTED)["result"]["result"]["value"])]
            rec(step=pg, exits=[o.code, s.code], grid=grid_lines(s.out), expected=dom, snapshot=s.out, stderr=s.err)
        # 5. Cost: wall time of `abx snapshot` (CLI, uv startup included) on large pages, 3 each.
        for pg in ("big.html?count", "big.html", "twogrids.html"):
            o = cmd("open", f"{edge}/{pg}")
            times, lens, gl = [], [], None
            for _ in range(3):
                s = cmd("snapshot")
                times.append(round(s.t1 - s.t0, 3))
                lens.append(len(s.out))
                gl = grid_lines(s.out)
            rec(step=f"cost {pg}", exits=[o.code], snapshot_s=times, out_chars=lens, grid=gl)
    finally:
        srv.shutdown()
        rows_out.close()
