#!/usr/bin/env python3
"""#175 RW1 end-to-end with real `abx` commands on a throwaway Chrome, local pages only, pacing ON.

b = http://[::1]:<pb>/ always answers 429 (pacing skips only "localhost" and "127.0.0.1", so ::1 is paced). Each
scenario starts its own Chrome, whose tab starts at about:blank, so the first `open` leaves about:blank in history.

  abx-back      open b (429), `abx back` to about:blank, open b again
  click-back    open b (429), click the page's own "Go back" button (history.back()) to about:blank, open b again
  click-blank   open b (429), click the page's link to about:blank, open b again

RW1: the act in the middle lands on a page with no hostname and no HTTP status, so nothing answered; b's streak must
stay {'::1': 1} and the second 429 must wait 240-288 s (main and the branch before the fix: 120-144 s, streak {}).

Usage: python3 e2e_hostless.py --abx <dir with abx's pyproject> --cdp <port> --pb <port> --scratch <dir> --label L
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
for a in ("--cdp", "--pb"):
    ap.add_argument(a, type=int, required=True)
args = ap.parse_args()
assert args.cdp == 9335 or 9340 <= args.cdp <= 9349, "lane ports only"
assert 8771 <= args.pb <= 8799, "lane ports only"

B = f"http://[::1]:{args.pb}"
B_HITS = []
PAGE = {
    "/abx-back": "<p>slow down</p>",
    "/click-back": '<p>slow down</p><button onclick="history.back()">Go back</button>',
    "/click-blank": '<p>slow down</p><a href="about:blank">Leave</a>',
}


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


class Busy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in PAGE:
            self.send_response(404)
            self.end_headers()
            return
        B_HITS.append((round(time.time(), 3), self.path))
        self.send_response(429)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(f"<title>Too Many Requests</title>{PAGE[self.path]}".encode())

    def log_message(self, *a):
        pass


server = V6(("::1", args.pb), Busy)
threading.Thread(target=server.serve_forever, daemon=True).start()


def env(home, profile):
    e = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}  # pacing ON: no ABX_PACE
    return dict(e, ABX_PORT=str(args.cdp), ABX_PROFILE=str(profile), ABX_HOME=str(home), ABX_AGENT="c2-175")


def state(home):
    p = home / "pacing.json"
    return json.loads(p.read_text()) if p.exists() else {}


def abx(home, profile, *argv):
    t0 = time.time()
    r = subprocess.run(["uv", "run", "--project", args.abx, "abx", *argv], env=env(home, profile),
                       capture_output=True, text=True)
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


def click(home, profile, label):
    r, _ = abx(home, profile, "snapshot")
    ref = next(m.group(1) for line in r.stdout.splitlines() if label in line
               for m in [re.search(r"\b(e\d+)\b", line)] if m)
    return abx(home, profile, "click", ref)


def kill(profile):
    subprocess.run(["pkill", "-f", f"user-data-dir={profile}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={profile}"], capture_output=True)
    time.sleep(1)


def scenario(name):
    run = Path(args.scratch) / args.label / name
    home, profile = run / "home", run / "profile"
    home.mkdir(parents=True, exist_ok=True)
    profile.mkdir(parents=True, exist_ok=True)
    print(f"=============== scenario {name} ({args.label}) ===============", flush=True)
    try:
        first, _ = abx(home, profile, "open", f"{B}/{name}")
        middle, _ = (abx(home, profile, "back") if name == "abx-back"
                     else click(home, profile, "Go back" if name == "click-back" else "Leave"))
        landed = re.search(r"url=(\S*)", middle.stdout)
        after = state(home).get("backoff")
        second, t1 = abx(home, profile, "open", f"{B}/{name}")
        w1, w2 = backoff_wait(first.stdout)[1], backoff_wait(second.stdout)
        held = state(home).get("next", {}).get("::1", 0) - t1
        ok = (after == {"::1": 1} and w2[0] == "::1" and w2[1] is not None and 240 <= w2[1] <= 288
              and held >= 235)
        print(f"RESULT {name}: first 429 wait={w1}s; middle act landed on {landed.group(1) if landed else '?'}; "
              f"backoff after it={after}; second 429 wait={w2[1]}s (from {w2[0]}); ::1 held {held:.1f}s after exit; "
              f"streak now={state(home).get('backoff')}; expected 240-288 s and streak kept: "
              f"{'PASS' if ok else 'FAIL'}\n", flush=True)
        return ok
    finally:
        kill(profile)


try:
    names = ["abx-back", "click-back", "click-blank"]
    oks = [scenario(n) for n in names]
    print(f"b-server document hits: {B_HITS}")
    print(f"SUMMARY {args.label}: " + " ".join(f"{n}={'PASS' if ok else 'FAIL'}" for n, ok in zip(names, oks)))
    raise SystemExit(0 if all(oks) else 1)
finally:
    server.shutdown()
