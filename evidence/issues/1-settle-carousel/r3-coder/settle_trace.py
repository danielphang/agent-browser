#!/usr/bin/env python3
"""Verifier r2 (#1): trace every settle poll (time, href, text length, readyState, element count) during `abx open`
and `abx click`, in-process, by wrapping abx.page.Tab.read. Runs the abx found on sys.path (use --project to pick).

usage: VSCRATCH=<dir> uv run --project <abx project> python <this> <label> <open url> [<button name to click>]
Throwaway Chrome on 9337 with a scratch profile; pages served by the caller. Never touches 9222.
"""
import os, re, sys, time, io, contextlib
import abx.page as page, abx.cli as cli
label, url = sys.argv[1], sys.argv[2]
button = sys.argv[3] if len(sys.argv) > 3 else None
os.environ.update(ABX_PORT="9337", ABX_PROFILE=os.environ["VSCRATCH"] + "/profile-trace",
                  ABX_HOME=os.environ["VSCRATCH"] + "/home-trace", ABX_PACE="0", ABX_AGENT="vtr")
orig, T0 = page.Tab.read, [0.0]
async def read(self, expr, default, wait=5.0):
    v = await orig(self, expr, default, wait)
    if "readyState" in expr:
        print(f"  poll t={time.monotonic() - T0[0]:5.2f} {v}", flush=True)
    return v
page.Tab.read = read
def run(*a):
    T0[0] = time.monotonic()
    print(f"[{label}] $ abx {' '.join(a)}", flush=True)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            cli.main(list(a))
        except SystemExit:
            pass
    print("\n".join("  | " + l for l in out.getvalue().splitlines()), f"\n  ({time.monotonic() - T0[0]:.2f} s)", flush=True)
    return out.getvalue()
run("open", "about:blank")
run("open", url)
if button:
    s = run("snapshot")
    r = next((m.group(1) for m in (re.match(r'^\s*- button "' + re.escape(button) + r'" \[(e\d+)\]', l)
                                   for l in s.splitlines()) if m), "e0")
    run("click", r)
run("text")
