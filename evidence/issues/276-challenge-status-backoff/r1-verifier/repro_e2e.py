#!/usr/bin/env python3
"""#276 verifier r1: the real abx CLI on a throwaway Chrome (port 9341, scratch profile) against local block pages.

    python3 repro_e2e.py <tree>    # <tree> holds abx/ (branch worktree, or the main-code tree)

Local servers only: [::1]:8791 (block pages) and 127.0.0.1:8792 (a 200 page linking to a [::1] block page).
Each scenario has its own ABX_HOME and ABX_AGENT, pacing on (ABX_PACE unset; 127.0.0.1 is never paced, ::1 is).
Prints per scenario: exit code, stdout, pacing.json backoff, seconds ::1 is held after exit, actions.jsonl statuses.
Kills the Chrome it launched (matched by its profile path) on exit."""
import http.server
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

TREE = Path(sys.argv[1]).resolve()
CDP_PORT, V6, V4 = 9341, 8791, 8792
assert CDP_PORT not in (9222, 9333, 9334, 9335)
SCR = Path(tempfile.mkdtemp(prefix="v276-e2e-"))
PROFILE = SCR / "profile"
PROFILE.mkdir()

PAGES = {  # path -> (status, title)
    "/blk429": (429, "Just a moment..."),
    "/blk503": (503, "Just a moment..."),
    "/blk403": (403, "Just a moment..."),
    "/cf429": (429, "Access denied | shop.test used Cloudflare to restrict access"),
    "/tmr429": (429, "Too Many Requests"),
    "/ok": (200, "fine"),
}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        status, title = PAGES.get(path, (404, "nope"))
        body = f"<title>{title}</title><p>local page {path}</p>"
        if path == "/ok":
            body += f'<a href="http://[::1]:{V6}/blk429">to the block page</a>'
        self.send_response(status)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


class V6Server(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


for srv in (V6Server(("::1", V6), H), http.server.ThreadingHTTPServer(("127.0.0.1", V4), H)):
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def abx(env, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "abx", *a], env=env, capture_output=True,
                       text=True, timeout=600, cwd=TREE)
    t1 = time.time()
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{t1 - t0:.1f}s]\n{p.stdout.rstrip()}")
    if p.stderr.strip():
        print(f"[stderr] {p.stderr.strip()[-400:]}")
    return p, t1


def state(home, t1):
    st = json.loads((home / "pacing.json").read_text()) if (home / "pacing.json").exists() else {}
    held = st.get("next", {}).get("::1", 0) - t1
    rows = [json.loads(line) for f in home.glob("runs/*/actions.jsonl") for line in f.read_text().splitlines()]
    print(f"  pacing.json backoff={st.get('backoff')} mult={st.get('mult')} ::1 held {held:.0f}s after exit")
    print(f"  actions.jsonl (command, status, result)={[(r['command'], r['status'], r['result'][:40]) for r in rows]}")


def env_for(name, **extra):
    home = SCR / f"home-{name}"
    env = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
    env.update(ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(home), ABX_AGENT=f"v{name}", **extra)
    return env, home


try:
    print(f"tree={TREE} chrome port={CDP_PORT} scratch={SCR}")
    for name, path in [("a", "/blk429"), ("b", "/blk503"), ("c", "/blk403"), ("d", "/cf429"), ("e", "/tmr429")]:
        print(f"\n=== {name}: abx open http://[::1]:{V6}{path}  {PAGES[path]}")
        env, home = env_for(name)
        p, t1 = abx(env, "open", f"http://[::1]:{V6}{path}")
        state(home, t1)
        if name == "a":
            print(f"\n=== a2: next act on ::1 in the same ABX_HOME (ABX_MAX_WAIT=30): abx open http://[::1]:{V6}/ok")
            env["ABX_MAX_WAIT"] = "30"
            p, t1 = abx(env, "open", f"http://[::1]:{V6}/ok")
            state(home, t1)

    print(f"\n=== f: click from a 200 page on 127.0.0.1 (never paced) to the [::1] 429 block page (landed domain ::1)")
    env, home = env_for("f")
    abx(env, "open", f"http://127.0.0.1:{V4}/ok")
    p, _ = abx(env, "snapshot")
    ref = re.search(r'link "to the block page" \[(\w+)\]', p.stdout).group(1)
    p, t1 = abx(env, "click", ref)
    state(home, t1)
finally:
    out = subprocess.run(["pgrep", "-f", "--", f"Google Chrome --user-data-dir={PROFILE}"], capture_output=True,
                         text=True).stdout.split()
    for pid in out:
        subprocess.run(["kill", pid])
    print(f"\nkilled test Chrome pids {out}")
