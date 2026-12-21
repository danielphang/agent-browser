"""#355 rf1 coder: the r1 verifier's checks (r1-verifier/edges_check.py, its pages) plus a plain click on a button that
shows another word while the pointer is on it, main vs branch.

    ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/rf1-coder/rf1_check.py:<follow|edges|upload|race>

Prints ROW lines; asserts nothing."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "edges_check", Path(__file__).resolve().parents[1] / "r1-verifier" / "edges_check.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
edges, upload, race = v.edges, v.upload, v.race


@v.serve
def follow(t):
    """edges.html's "Following" button shows "Unfollow" while the pointer is on it: a plain click on it (the pointer
    starts elsewhere), 3 loads; then hover and click."""
    for i in range(3):
        t.abx("open", f"{v.URL}/edges.html?follow={i}")
        s = t.abx("snapshot")
        b = t.ref(s.out, "button", "Following")
        c = t.abx("click", b)
        print(f"ROW click Following {b} load={i} exit={c.code} {c.line1[:120]!r} log={v.log(t)}", flush=True)
