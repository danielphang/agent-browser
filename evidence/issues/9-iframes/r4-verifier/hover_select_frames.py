#!/usr/bin/env python3
"""rf3-coder repro: abx hover and abx select on refs inside a same-origin and a cross-site (out-of-process) iframe.
Local pages only (pages/ served on 127.0.0.1:8773, cross-site = localhost:8773); throwaway Chrome on CDP 9337 with a
scratch profile (never 9222 / ~/.agent-chrome). Usage: hover_select_frames.py <abx project> <scratch dir> <out file>"""
import functools, http.server, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

ABX, S, OUT = sys.argv[1], Path(sys.argv[2]), open(sys.argv[3], "w")
PAGES = Path(__file__).resolve().parent / "pages"
shutil.rmtree(S, ignore_errors=True)
(S / "profile").mkdir(parents=True); (S / "home").mkdir()
PORT, CDP = 8773, 9337
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(
    http.server.SimpleHTTPRequestHandler, directory=str(PAGES)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(S / "profile"), ABX_HOME=str(S / "home"), ABX_PACE="0",
           ABX_AGENT="rf3")
REF = re.compile(r'^\s*- (\w+) "([^"]*)"[^\[]*\[(\w+)\]')
results = []


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    OUT.write(f"$ abx {' '.join(a)}\nexit={p.returncode}\n{p.stdout}{p.stderr}\n"); OUT.flush()
    return p


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), None)


def check(name, ok, detail=""):
    results.append(ok)
    OUT.write(f"{'PASS' if ok else 'FAIL'} {name} {detail}\n\n"); OUT.flush()


try:
    abx("open", f"http://127.0.0.1:{PORT}/fselmain.html")
    for _ in range(12):
        s = abx("snapshot").stdout
        if ref(s, "button", "same menu button") and ref(s, "button", "cross menu button"):
            break
        time.sleep(0.5)
    for k in ("same", "cross"):
        mb, sel = ref(s, "button", f"{k} menu button"), ref(s, "combobox", f"{k} country")
        check(f"{k}: refs are frame refs", bool(mb and sel and mb.startswith("f") and sel.startswith("f")), f"{mb} {sel}")
        before = abx("snapshot").stdout
        h = abx("hover", mb or "e0")
        after = abx("snapshot").stdout
        check(f"{k}: hover exit 0, hidden item listed only after hover",
              h.returncode == 0 and f"{k} hidden item" not in before and f"{k} hidden item" in after)
        r = abx("select", sel or "e0", "France")
        after = abx("snapshot").stdout
        check(f"{k}: select exit 0, trusted change in that frame",
              r.returncode == 0 and 'selected: "France"' in r.stdout and f"{k} changed France trusted=true" in after)
finally:
    srv.shutdown()
    subprocess.run(["pkill", "-f", f"user-data-dir={S / 'profile'}"])
OUT.write(f"SUMMARY {sum(results)}/{len(results)} PASS\n")
sys.exit(0 if all(results) else 1)
