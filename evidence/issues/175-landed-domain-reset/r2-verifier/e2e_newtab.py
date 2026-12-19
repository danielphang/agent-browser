#!/usr/bin/env python3
"""Finding V2 reproduction (not a check): a results list whose links open in a new tab, worked the way
skills/browser/SKILL.md says (`click` a result, read it, `abx back` closes the tab and returns to the list).
Pacing ON, local only.

x = http://x.localhost:<pa>/   the list: three links, target=_blank, to http://[::1]:<pb>/r1 /r2 /r3
y = http://[::1]:<pb>/r<n>     answers 429, then 200, then 429 (one per document request)

open x; click r1 (new tab, 429); back (closes it); click r2 (new tab, 200); back; click r3 (new tab, 429).
The 429s are not consecutive (a 200 came between), so "n-th in a row" (DESIGN-abx.md Pacing) makes the third
click's 429 the first of a new streak on every domain: 120-144 s.

Usage: python3 e2e_newtab.py --abx <dir> --cdp <port> --pa <port> --pb <port> --scratch <dir> --label L
"""
import argparse
import http.server
import json
import os
import re
import socket
import subprocess
import threading
import time
from pathlib import Path

ap = argparse.ArgumentParser()
for a in ("--abx", "--scratch", "--label"):
    ap.add_argument(a, required=True)
for a in ("--cdp", "--pa", "--pb"):
    ap.add_argument(a, type=int, required=True)
args = ap.parse_args()
assert args.cdp not in {9222, 9333, 9334, 9335}

RUN = Path(args.scratch) / args.label
PROFILE, HOME = RUN / "profile", RUN / "home"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
X, Y = f"http://x.localhost:{args.pa}", f"http://[::1]:{args.pb}"
SEQ, HITS = [429, 200, 429], []


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


class List(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        links = "".join(f'<p><a href="{Y}/r{i}" target="_blank">result {i}</a></p>' for i in (1, 2, 3))
        self.wfile.write(f"<title>List</title><h1>results</h1>{links}".encode())

    def log_message(self, *a):
        pass


class Result(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404)
            self.end_headers()
            return
        code = SEQ[min(len(HITS), len(SEQ) - 1)]
        HITS.append((round(time.time(), 3), self.path, code))
        self.send_response(code)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(f"<title>Y {code}</title><p>{code}</p>".encode())

    def log_message(self, *a):
        pass


servers = [http.server.ThreadingHTTPServer(("127.0.0.1", args.pa), List), V6(("::1", args.pa), List),
           V6(("::1", args.pb), Result)]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()
ENV = dict({k: v for k, v in os.environ.items() if not k.startswith("ABX_")}, ABX_PORT=str(args.cdp),
           ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_AGENT="v175n")


def state():
    p = HOME / "pacing.json"
    return json.loads(p.read_text()) if p.exists() else {}


def abx(*argv):
    t0 = time.time()
    r = subprocess.run(["uv", "run", "--project", args.abx, "abx", *argv], env=ENV, capture_output=True, text=True)
    t1 = time.time()
    st = state()
    print(f"$ abx {' '.join(argv)}   [t0={t0:.3f} t1={t1:.3f} took={t1 - t0:.1f}s exit={r.returncode}]")
    print("--- stdout\n" + r.stdout.rstrip() + "\n--- stderr\n" + r.stderr.rstrip())
    print(f"--- pacing.json backoff={st.get('backoff')} next-minus-t1="
          f"{ {d: round(v - t1, 1) for d, v in st.get('next', {}).items()} }\n", flush=True)
    return r


def click_result(i):
    snap = abx("snapshot").stdout
    ref = next(m.group(1) for line in snap.splitlines() if f'"result {i}"' in line
               for m in [re.search(r"\[(e\d+)\]", line)] if m)
    return abx("click", ref)


try:
    abx("open", X + "/")
    waits, streaks = [], []
    for i in (1, 2, 3):
        m = re.search(r"waits (\d+)s", click_result(i).stdout)
        waits.append(int(m.group(1)) if m else None)
        streaks.append(state().get("backoff"))
        if i < 3:
            abx("back")
    print(f"y-server document hits: {HITS}")
    ok = waits[2] is not None and 120 <= waits[2] <= 144
    print(f"SUMMARY {args.label}: 429 waits={waits}; streak after each click={streaks}; third click's 429 "
          f"(first after a 200) waits 120-144 s: {'PASS' if ok else 'FAIL'}")
    raise SystemExit(0 if ok else 1)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    for s in servers:
        s.shutdown()
