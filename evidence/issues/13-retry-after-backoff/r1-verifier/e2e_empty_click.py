"""Verifier e2e for #13: drive the real abx CLI against a throwaway Chrome (port 9351, scratch profile) and a local
[::1] server (domain "::1", so pacing applies). Never touches 9222/~/.agent-chrome. Writes e2e-empty-click.txt next to itself (S9 only; derived from e2e.py).

Scenarios: 429 with body (open), 429/503 with EMPTY body (Chrome shows its own error page), 503 with body,
click on a link that lands on 429, click target=_blank to 429, 200 resets the streak, ABX_PACE=0 still logs status,
next act on a held domain waits without hitting the server.
"""
import http.server
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from contextlib import suppress
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SCR = Path(os.environ["VSCRATCH"])
PROFILE = SCR / "profile"
PORT, WEB = 9352, 8794
assert PORT not in (9222, 9333, 9334, 9335)
BASE = f"http://[::1]:{WEB}"
HITS = []
OUT = (HERE / "e2e-empty-click.txt").open("w")


def log(*a):
    print(*a, file=OUT, flush=True)
    print(*a, flush=True)


class Srv(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append((round(time.time(), 3), self.path))
        p = self.path.split("?")[0]
        code, body = {
            "/ok": (200, b"<title>ok</title><p>fine</p><a href='/busy?from=click'>busy link</a> "
                         b"<a href='/busy?from=blank' target='_blank'>busy blank</a> <a href='/empty429?from=click'>empty link</a>"),
            "/busy": (429, b"<title>Too Many Requests</title><p>slow down</p>"),
            "/svc503": (503, b"<title>Unavailable</title><p>later</p>"),
            "/empty429": (429, b""),
            "/empty503": (503, b""),
        }.get(p, (404, b"<title>nf</title>"))
        self.send_response(code)
        if code in (429, 503):
            self.send_header("Retry-After", "120")
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def env_for(home, pace=True):
    e = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(home), ABX_AGENT="v")
    e.pop("ABX_PACE", None)
    if not pace:
        e["ABX_PACE"] = "0"
    return e


def abx(home, *a, pace=True, timeout=90):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=env_for(home, pace),
                       capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    log(f"\n$ ABX_HOME={home.name}{'' if pace else ' ABX_PACE=0'} abx {' '.join(a)}   [{time.time() - t0:.1f}s]")
    log(f"exit={p.returncode}\n--- stdout\n{p.stdout.rstrip()}\n--- stderr\n{p.stderr.rstrip()}")
    return p


def state(home):
    with suppress(OSError, ValueError):
        return json.loads((home / "pacing.json").read_text())
    return {}


def rows(home):
    return [json.loads(l) for f in (home / "runs").glob("*/actions.jsonl") for l in f.read_text().splitlines()]


def show_state(home, tag):
    st = state(home)
    nxt = st.get("next", {}).get("::1")
    log(f"[{tag}] pacing.json backoff={st.get('backoff')} next[::1]-now={None if nxt is None else round(nxt - time.time(), 1)}"
        f"  last log row status={rows(home)[-1].get('status') if rows(home) else None}"
        f" result={rows(home)[-1].get('result') if rows(home) else None!r}")
    return st


def release(home):
    """Make the held domain available now (simulates the wait having passed) without touching the streak."""
    st = state(home)
    st.setdefault("next", {})["::1"] = time.time() - 1
    (home / "pacing.json").write_text(json.dumps(st))


def ref_of(snap, name):
    for line in snap.splitlines():
        if name in line and "[e" in line:
            return line.split("[e", 1)[1].split("]", 1)[0].join(["e", ""])
    return None


def main():
    srv = Srv(("::1", WEB), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        # S9: click a link that lands on a 429 with an EMPTY body (Chrome error page): which domain/status is recorded?
        log("=== S9 click link -> empty-body 429 (Chrome error page) ===")
        h = SCR / "h9"; h.mkdir()
        abx(h, "open", BASE + "/ok?s=9")
        snap = abx(h, "snapshot").stdout
        r = ref_of(snap, "empty link")
        log(f"ref for 'empty link': {r}")
        release(h)
        abx(h, "click", r)
        st = show_state(h, "S9 after click")
        log(f"full pacing.json: {json.dumps(st)}")
        log(f"last log row: {json.dumps(rows(h)[-1])}")
        abx(h, "text")
    finally:
        srv.shutdown()
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        log(f"\n=== all server hits ===\n" + "\n".join(map(str, HITS)))


if __name__ == "__main__":
    main()
