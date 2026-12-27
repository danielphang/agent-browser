"""#171 verifier r1: `abx back` through the real CLI, once per abx tree (main, branch), on local pages.

Usage: python3 repro_v.py <abx project dir> <label> <out.jsonl>
Same harness as ../r1-coder/repro.py (throwaway Chrome on 9346, ABX_PACE=0, this branch's stealth-check/server.py on
8786 serving a copy of stealth-check/www plus www-extra/, every GET logged), written independently of it. Scenarios:
  A. the issue's proof: back.html?nostore (2 s, no-store), click "Next page" (sets a cookie, so Chrome must fetch S
     again), back must print url=S, and the server must see S twice.
  B. paths the tests miss: the page being left (bunext.html) has a beforeunload handler, light (0 ms) or one that
     holds the main thread 1.5 s / 3 s. A beforeunload can delay the start of a browser-initiated navigation, so a
     read sent right after navigateToHistoryEntry may reach the page being left before Chrome starts holding messages.
  C. slow body: S's headers (no-store) arrive at once and its body after 2 s (server on 127.0.0.1:8788), so the
     back commits early and the document stays `loading`; back must print url=S and wait for the body.
One JSON line per run; transcript of every command next to OUT. Kills Chrome and the servers at the end.
"""
import http.server
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time

TREE, LABEL, OUT = sys.argv[1:4]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PORT, WEB, WEBSB = 9346, 8786, 8788
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"v171-{LABEL}-"))
HDRLOG = RUN / "headers.jsonl"
POSTLOG = RUN / "probe.jsonl"
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "v171"}
BASE = f"http://127.0.0.1:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
SB_HITS = []


def abx(*a):
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                           timeout=120, cwd=ROOT)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 120 s")
    secs = time.time() - t0
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p, secs


def ref(snap, role, name):
    for line in snap.splitlines():
        if line.strip().startswith(f'- {role} "{name}" [e'):
            return line.split("[")[-1].split("]")[0]
    return "e0"


def url_line(out):
    return next((l for l in out.splitlines() if l.startswith("url=")), None)


def gets(path):
    return sum(json.loads(l)["path"] == path for l in HDRLOG.read_text().splitlines())


def emit(row):
    row = {"tree": LABEL, **row}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")


def scenario(name, start, i, link=None, second=None, count=None, extra=None):
    o, _ = abx("open", start)
    if second:
        c, _ = abx("open", second)
    else:
        s, _ = abx("snapshot")
        c, _ = abx("click", ref(s.stdout, "link", link))
    b, secs = abx("back")
    t, _ = abx("text")
    emit({"scenario": name, "run": i, "exits": [o.returncode, c.returncode, b.returncode],
          "went_to": url_line(c.stdout), "back_url_line": url_line(b.stdout),
          "back_reports_previous_page": (url_line(b.stdout) or "").startswith(f"url={start} title="),
          "back_secs": round(secs, 2), "server_gets_of_previous_page": count() if count else gets(start[len(BASE):]),
          "text_after_back_tail": t.stdout.strip()[-80:], **(extra() if extra else {}), "back_stdout": b.stdout})


class SlowBody(http.server.BaseHTTPRequestHandler):
    """Headers and the first half of the page at once, the rest (and the end of the document) after 2 s."""

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        SB_HITS.append(self.path)
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b'<!doctype html><title>Slow body</title><p>first half</p>'
                         + f'<a href="{BASE}/back.html?next">Next page</a>'.encode() + b" " * 2048)
        self.wfile.flush()
        time.sleep(2)
        self.wfile.write(b"<p>SECOND-HALF-ARRIVED</p>")

    def log_message(self, *a):
        pass


def beacons():
    return {"beforeunload_beacons": [l.strip() for l in POSTLOG.read_text().splitlines()] if POSTLOG.exists() else []}


www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
for extra in (HERE / "www-extra").glob("*"):
    shutil.copy(extra, www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(POSTLOG),
                        str(WEB), str(HDRLOG)])
sb = http.server.ThreadingHTTPServer(("127.0.0.1", WEBSB), SlowBody)
threading.Thread(target=sb.serve_forever, daemon=True).start()
try:
    time.sleep(1)
    for i in range(1, 4):
        scenario("A: issue proof: slow no-store S, Next page sets a cookie (Chrome fetches S again)",
                 f"{BASE}/back.html?nostore&vrun={i}", i, link="Next page")
        for ms in (0, 1500, 3000):
            scenario(f"B: slow no-store S; page being left has a beforeunload holding the main thread {ms} ms",
                     f"{BASE}/back.html?nostore&bu={ms}&vrun={i}", i, second=f"{BASE}/bunext.html?bu={ms}&vrun={i}",
                     extra=beacons)
        n0 = len(SB_HITS)
        scenario("C: slow body: S's headers at once, body after 2 s (no-store), Next page sets a cookie",
                 f"http://127.0.0.1:{WEBSB}/sb?vrun={i}", i, link="Next page", count=lambda n0=n0: len(SB_HITS) - n0)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    sb.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
