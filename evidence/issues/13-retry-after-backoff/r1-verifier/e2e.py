"""Verifier e2e for #13: drive the real abx CLI against a throwaway Chrome (port 9351, scratch profile) and a local
[::1] server (domain "::1", so pacing applies). Never touches 9222/~/.agent-chrome. Writes e2e.txt next to itself.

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
PORT, WEB = 9351, 8793
assert PORT not in (9222, 9333, 9334, 9335)
BASE = f"http://[::1]:{WEB}"
HITS = []
OUT = (HERE / "e2e.txt").open("w")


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
                         b"<a href='/busy?from=blank' target='_blank'>busy blank</a>"),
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
        # S1: open -> 429 with body, then next open on the same domain must wait without hitting the server.
        log("=== S1 open 429 with body; next act on that domain waits ===")
        h = SCR / "h1"; h.mkdir()
        abx(h, "open", BASE + "/busy?s=1")
        show_state(h, "S1 after 429")
        n_hits = len(HITS)
        t0 = time.time()
        with (SCR / "s1b.out").open("w") as fo, (SCR / "s1b.err").open("w") as fe:
            p = subprocess.Popen(["uv", "run", "--project", str(ROOT / "abx"), "abx", "open", BASE + "/ok?s=1b"],
                                 env=env_for(h), stdout=fo, stderr=fe, cwd=ROOT, start_new_session=True)
        time.sleep(8)
        running = p.poll() is None
        with suppress(ProcessLookupError):
            os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        log(f"\n$ abx open {BASE}/ok?s=1b  (killed after 8 s) running_at_8s={running}\n--- stderr\n"
            f"{(SCR / 's1b.err').read_text().rstrip()}\n--- server hits during it: {HITS[n_hits:]}")

        # S2: 200 resets the streak (after releasing the hold); a second 429 is 120 s again, not 240 s.
        log("\n=== S2 streak: 429, 429 -> n=2; 200 resets; 429 -> n=1 ===")
        release(h); abx(h, "open", BASE + "/busy?s=2a"); show_state(h, "S2 second 429")
        release(h); abx(h, "open", BASE + "/ok?s=2b"); show_state(h, "S2 after 200")
        release(h); abx(h, "open", BASE + "/busy?s=2c"); show_state(h, "S2 429 after reset")

        # S3: click a link on a 200 page that lands on a 429 page.
        log("\n=== S3 click link -> 429 ===")
        h = SCR / "h3"; h.mkdir()
        abx(h, "open", BASE + "/ok?s=3")
        snap = abx(h, "snapshot").stdout
        r = ref_of(snap, "busy link")
        log(f"ref for 'busy link': {r}")
        release(h)
        if r:
            abx(h, "click", r)
        show_state(h, "S3 after click")

        # S4: click a target=_blank link that lands on a 429 page in a new tab.
        log("\n=== S4 click target=_blank -> 429 in new tab ===")
        h = SCR / "h4"; h.mkdir()
        abx(h, "open", BASE + "/ok?s=4")
        snap = abx(h, "snapshot").stdout
        r = ref_of(snap, "busy blank")
        log(f"ref for 'busy blank': {r}")
        release(h)
        if r:
            abx(h, "click", r)
        show_state(h, "S4 after click")

        # S5: 503 with body.
        log("\n=== S5 open 503 with body ===")
        h = SCR / "h5"; h.mkdir()
        abx(h, "open", BASE + "/svc503?s=5"); show_state(h, "S5")

        # S6/S7: 429 / 503 with an EMPTY body (Chrome replaces it with its own error page).
        for tag, path in (("S6", "/empty429"), ("S7", "/empty503")):
            log(f"\n=== {tag} open {path} (empty body) ===")
            h = SCR / f"h{tag}"; h.mkdir()
            abx(h, "open", BASE + path + f"?s={tag}"); show_state(h, tag)
            abx(h, "text")

        # S8: ABX_PACE=0 -> no hold, but status still logged.
        log("\n=== S8 ABX_PACE=0 open 429 ===")
        h = SCR / "h8"; h.mkdir()
        abx(h, "open", BASE + "/busy?s=8", pace=False); show_state(h, "S8")
    finally:
        srv.shutdown()
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        log(f"\n=== all server hits ===\n" + "\n".join(map(str, HITS)))


if __name__ == "__main__":
    main()
