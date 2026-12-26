#!/usr/bin/env python3
"""#175 main vs branch after the merge with origin/main, real `abx` on a throwaway Chrome, local pages only, pacing ON.

#275 (from main) paces `abx back` on the page it loads, so main may now keep b's streak on the issue's `back` paths.
Scenarios, each in its own Chrome:
  issue-back   the issue's path: open a, click a's link to b (429), `abx back` to a, open b again
  click-home   open b (429), click the 429 page's own link to a (200, fetched fresh), open b again
b = http://[::1]:<pb>/ always answers 429; a = http://a.localhost:<pa>/ answers 200, no-store.
Expected with #175: b's second 429 waits 240-288 s, its streak kept at 1 after the middle act (main before #175:
120-144 s, b's streak ended). In issue-back the first 429 also holds a.localhost, the clicked page's site (#13 R2-1).
Usage: python3 e2e_after_merge.py --abx <dir with abx's pyproject> --cdp <port> --pa <port> --pb <port> --scratch <dir>
       --label L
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
assert args.cdp == 9335 or 9340 <= args.cdp <= 9349, "lane ports only"
assert 8771 <= args.pa <= 8799 and 8771 <= args.pb <= 8799, "lane ports only"

A, B = f"http://a.localhost:{args.pa}", f"http://[::1]:{args.pb}"


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


def handler(status, body):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/favicon.ico":
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(status)
            self.send_header("Content-Type", "text/html")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *a):
            pass
    return H


SiteA = handler(200, f'<title>A</title><p>site a</p><a href="{B}/busy">to b</a>')
Busy = handler(429, f'<title>Too Many Requests</title><p>slow down</p><a href="{A}/">Home</a>')
servers = [http.server.ThreadingHTTPServer(("127.0.0.1", args.pa), SiteA), V6(("::1", args.pa), SiteA),
           V6(("::1", args.pb), Busy)]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()


def abx(home, profile, *argv):
    e = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}  # pacing ON: no ABX_PACE
    e.update(ABX_PORT=str(args.cdp), ABX_PROFILE=str(profile), ABX_HOME=str(home), ABX_AGENT="c2-175-merge")
    t0 = time.time()
    r = subprocess.run(["uv", "run", "--project", args.abx, "abx", *argv], env=e, capture_output=True, text=True)
    t1 = time.time()
    p = home / "pacing.json"
    st = json.loads(p.read_text()) if p.exists() else {}
    print(f"$ abx {' '.join(argv)}   [took={t1 - t0:.1f}s exit={r.returncode}]\n--- stdout\n{r.stdout.rstrip()}\n"
          f"--- stderr\n{r.stderr.rstrip()}\n--- pacing.json backoff={st.get('backoff')} next-minus-t1="
          f"{ {d: round(v - t1, 1) for d, v in st.get('next', {}).items()} }\n", flush=True)
    return r, st, t1


def click(home, profile, label):
    r, _, _ = abx(home, profile, "snapshot")
    ref = next(m.group(1) for line in r.stdout.splitlines() if label in line
               for m in [re.search(r"\b(e\d+)\b", line)] if m)
    return abx(home, profile, "click", ref)


def wait_of(out):
    m = re.search(r"backoff: HTTP 429 from (\S+); the next act there waits (\d+)s", out)
    return int(m.group(2)) if m else None


def scenario(name):
    run = Path(args.scratch) / args.label / name
    home, profile = run / "home", run / "profile"
    home.mkdir(parents=True, exist_ok=True)
    print(f"=============== scenario {name} ({args.label}) ===============", flush=True)
    try:
        if name == "issue-back":
            abx(home, profile, "open", A + "/")
            first, _, _ = click(home, profile, "to b")
            _, after, _ = abx(home, profile, "back")
            second, st, t1 = click(home, profile, "to b")
        else:
            first, _, _ = abx(home, profile, "open", B + "/busy")
            _, after, _ = click(home, profile, "Home")
            second, st, t1 = abx(home, profile, "open", B + "/busy")
        w1, w2 = wait_of(first.stdout), wait_of(second.stdout)
        kept = (after.get("backoff") or {}).get("::1") == 1
        ok = kept and w2 is not None and 240 <= w2 <= 288
        print(f"RESULT {name}: first 429 wait={w1}s; backoff after the middle act={after.get('backoff')}; second 429 "
              f"wait={w2}s; ::1 held {st.get('next', {}).get('::1', 0) - t1:.1f}s after exit; streak kept and "
              f"240-288 s: {'PASS' if ok else 'FAIL'}\n", flush=True)
        return ok
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={profile}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={profile}"], capture_output=True)
        time.sleep(1)


try:
    names = ["issue-back", "click-home"]
    oks = [scenario(n) for n in names]
    print(f"SUMMARY {args.label}: " + " ".join(f"{n}={'PASS' if ok else 'FAIL'}" for n, ok in zip(names, oks)))
    raise SystemExit(0 if all(oks) else 1)
finally:
    for s in servers:
        s.shutdown()
