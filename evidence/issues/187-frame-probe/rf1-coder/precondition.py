#!/usr/bin/env python3
"""#187 rf1 (finding V1): does t_abx check 145's precondition make main's abx print the same-origin iframe's url?

Real `abx` commands (from the project dir given) in a throwaway Chrome (port 9335, scratch profile), stealth-check/www
served on 127.0.0.1:8787, and a server on [::1]:8788 that answers every GET with 429 as t_abx.py's check_429 does
(t_abx runs the frames checks right after it). From several prior pages, runs each precondition, then `open` of
frames.html on 127.0.0.1, and prints the url= line `open` reports. Run from the worktree root:

    uv run --project <abx project> python evidence/issues/187-frame-probe/rf1-coder/precondition.py <abx project>

- `page2`: open http://localhost:8787/page2.html first (check 145's precondition at fb22ef69).
- `blank+page2`: about:blank, then page2 (ca1c73e6).
- `page2+blank+page2`: page2, about:blank, page2 (the rf1 precondition).
"""
import http.server
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
PROJECT = Path(sys.argv[1]).resolve()
RUN = Path(tempfile.mkdtemp(prefix="abx-187p-"))
WEB, BUSY = 8787, 8788
I, L = f"http://127.0.0.1:{WEB}", f"http://localhost:{WEB}"
P2 = L + "/page2.html?tag=framesprev"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="pre187")
ENV.pop("VIRTUAL_ENV", None)
PRIORS = [f"http://[::1]:{BUSY}/first", I + "/no-such-page.html", I + "/index.html?tag=prior",
          L + "/index.html?tag=prior", I + "/frames.html?tag=prior"]
PRECONDITIONS = {"page2": [P2], "blank+page2": ["about:blank", P2], "page2+blank+page2": [P2, "about:blank", P2]}


class Busy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(429)
        self.send_header("Retry-After", "120")
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<title>Too Many Requests</title><p>slow down</p>")

    def log_message(self, *a):
        pass


class BusyServer(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


def url_of(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJECT), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=120)
    return p.returncode, next((ln for ln in p.stdout.splitlines() if ln.startswith("url=")), p.stdout.strip()[:120])


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    log = RUN / "probe.jsonl"
    log.touch()
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                            str(log), str(WEB)])
    busy = BusyServer(("::1", BUSY), Busy)
    threading.Thread(target=busy.serve_forever, daemon=True).start()
    tally = {k: [0, 0] for k in PRECONDITIONS}
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(I + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        head = subprocess.run(["git", "-C", str(PROJECT), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True).stdout.strip() or "(not a git checkout)"
        print(f"abx project: {PROJECT} (git HEAD {head})", flush=True)
        print(f"launch: {url_of('open', I + '/index.html?tag=launch')}", flush=True)
        for prior in PRIORS:
            for name, steps in PRECONDITIONS.items():
                print(f"prior={prior} -> {url_of('open', prior)[1]}", flush=True)
                for u in steps:
                    url_of("open", u)
                code, line = url_of("open", I + "/frames.html?tag=frames")
                tell = "/frames.html?tag=frames title=Frames" not in line
                tally[name][tell] += 1
                print(f"  precondition={name}: exit={code} {line} -> {'IFRAME URL (tell)' if tell else 'ok'}",
                      flush=True)
        for name, (ok, tell) in tally.items():
            print(f"SUMMARY {name}: tell {tell}/{ok + tell}", flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        busy.shutdown()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
