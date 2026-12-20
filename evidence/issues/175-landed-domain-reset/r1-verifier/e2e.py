#!/usr/bin/env python3
"""#175 end-to-end proof with real `abx` commands on a throwaway Chrome, local pages only, pacing ON.

Two local sites that pacing does not skip (it skips only "localhost" and "127.0.0.1"):
  a = http://a.localhost:<pa>/      (Chrome resolves *.localhost to loopback) answers 200 with a link to b
  b = http://[::1]:<pb>/busy        always answers 429 (/busy with a body, /busy-empty with none: Chrome's error page)

Scenario "click": open a, click the link (lands on b's 429), back (paced on b, lands on a with 200), click again.
Scenario "open":  open a, open b/busy-empty (429), back, open b/busy-empty again.
The issue's Done-when: the second 429 on b waits 240-288 s (main: 120-144 s again).

Usage: python3 e2e.py --abx <dir with abx's pyproject> --cdp <port> --pa <port> --pb <port> --scratch <dir> --label L
Never uses 9222/9333/9334/9335 or a real profile.
"""
import argparse
import http.server
import json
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
PROFILE = RUN / "profile"
PROFILE.mkdir(parents=True, exist_ok=True)
A, B = f"http://a.localhost:{args.pa}", f"http://[::1]:{args.pb}"
B_HITS = []


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(f'<title>A</title><p>site a</p><a href="{B}/busy">to b</a>'.encode())

    def log_message(self, *a):
        pass


class Busy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404)
            self.end_headers()
            return
        B_HITS.append((round(time.time(), 3), self.path))
        self.send_response(429)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        if self.path == "/busy":
            self.wfile.write(b"<title>Too Many Requests</title><p>slow down</p>")

    def log_message(self, *a):
        pass


servers = [http.server.ThreadingHTTPServer(("127.0.0.1", args.pa), Site), V6(("::1", args.pa), Site),
           V6(("::1", args.pb), Busy)]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()


def env(home):
    import os
    e = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}  # pacing ON: no ABX_PACE
    return dict(e, ABX_PORT=str(args.cdp), ABX_PROFILE=str(PROFILE), ABX_HOME=str(home), ABX_AGENT="v175")


def state(home):
    p = home / "pacing.json"
    return json.loads(p.read_text()) if p.exists() else {}


def abx(home, *argv):
    t0 = time.time()
    r = subprocess.run(["uv", "run", "--project", args.abx, "abx", *argv], env=env(home), capture_output=True,
                       text=True)
    t1 = time.time()
    st = state(home)
    print(f"$ abx {' '.join(argv)}   [t0={t0:.3f} t1={t1:.3f} took={t1 - t0:.1f}s exit={r.returncode}]")
    print("--- stdout\n" + r.stdout.rstrip())
    print("--- stderr\n" + r.stderr.rstrip())
    print(f"--- pacing.json backoff={st.get('backoff')} next-minus-t1="
          f"{ {d: round(v - t1, 1) for d, v in st.get('next', {}).items()} }\n", flush=True)
    return r, t1


def backoff_wait(out):
    m = re.search(r"backoff: HTTP 429 from (\S+); the next act there waits (\d+)s", out)
    return (m.group(1), int(m.group(2))) if m else (None, None)


def click_link(home):
    r, _ = abx(home, "snapshot")
    ref = next(m.group(1) for line in r.stdout.splitlines() if "to b" in line
               for m in [re.search(r"\b(e\d+)\b", line)] if m)
    return abx(home, "click", ref)


def scenario(name):
    home = RUN / f"home-{name}"
    home.mkdir(parents=True, exist_ok=True)
    print(f"=============== scenario {name} ({args.label}) ===============", flush=True)
    abx(home, "open", A + "/")
    first, _ = click_link(home) if name == "click" else abx(home, "open", B + "/busy-empty")
    back, _ = abx(home, "back")
    after_back = state(home).get("backoff")
    second, t1 = click_link(home) if name == "click" else abx(home, "open", B + "/busy-empty")
    w1, w2 = backoff_wait(first.stdout)[1], backoff_wait(second.stdout)
    held = state(home)["next"].get("::1", 0) - t1
    ok = w2[0] == "::1" and w2[1] is not None and 240 <= w2[1] <= 288 and held >= 235
    print(f"RESULT {name}: first 429 wait={w1}s; backoff after back={after_back}; second 429 wait={w2[1]}s "
          f"(from {w2[0]}); ::1 held {held:.1f}s after exit; streak now={state(home).get('backoff')}; "
          f"Done-when (240-288 s) {'PASS' if ok else 'FAIL'}\n", flush=True)
    return ok


try:
    oks = [scenario("click"), scenario("open")]
    print(f"b-server document hits: {B_HITS}")
    print(f"SUMMARY {args.label}: click={'PASS' if oks[0] else 'FAIL'} open={'PASS' if oks[1] else 'FAIL'}")
    raise SystemExit(0 if all(oks) else 1)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    for s in servers:
        s.shutdown()
