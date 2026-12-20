#!/usr/bin/env python3
"""Finding V1 reproduction (not a check): `abx open` of a site that redirects to another site, pacing ON, local only.

r = http://r.localhost:<pa>/  always answers 302 -> http://[::1]:<pb>/go
b = http://[::1]:<pb>/go      answers 429, then 200, then 429 (one per document request)

open r (429 via the redirect), open r (200 via the redirect: the two 429s are not consecutive), open r (429).
"n-th in a row" (DESIGN-abx.md Pacing) says the third act's 429 is the first of a new streak: 120-144 s.

Usage: python3 e2e_redirect.py --abx <dir> --cdp <port> --pa <port> --pb <port> --scratch <dir> --label L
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
R, B = f"http://r.localhost:{args.pa}", f"http://[::1]:{args.pb}"
SEQ, HITS = [429, 200, 429], []


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


class Redirect(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(302 if self.path != "/favicon.ico" else 404)
        self.send_header("Location", f"{B}/go")
        self.end_headers()

    def log_message(self, *a):
        pass


class Busy(http.server.BaseHTTPRequestHandler):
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
        self.wfile.write(f"<title>B {code}</title><p>{code}</p>".encode())

    def log_message(self, *a):
        pass


servers = [http.server.ThreadingHTTPServer(("127.0.0.1", args.pa), Redirect), V6(("::1", args.pa), Redirect),
           V6(("::1", args.pb), Busy)]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()
ENV = dict({k: v for k, v in os.environ.items() if not k.startswith("ABX_")}, ABX_PORT=str(args.cdp),
           ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_AGENT="v175r")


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


try:
    waits = []
    for _ in SEQ:
        m = re.search(r"waits (\d+)s", abx("open", R + "/").stdout)
        waits.append(int(m.group(1)) if m else None)
    print(f"b-server document hits: {HITS}")
    ok = waits[2] is not None and 120 <= waits[2] <= 144
    print(f"SUMMARY {args.label}: 429 waits={waits}; streak after={state().get('backoff')}; third act's 429 "
          f"(first after a 200) waits 120-144 s: {'PASS' if ok else 'FAIL'}")
    raise SystemExit(0 if ok else 1)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    for s in servers:
        s.shutdown()
