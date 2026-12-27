"""#171 repro: `abx back` through the real CLI, once per abx tree (main, branch), on local pages.

Usage: python3 repro.py <abx project dir> <label> <out.jsonl> [--slow17]
abx launches a throwaway Chrome on 9346 (ABX_PROFILE in a temp dir, ABX_PACE=0). This branch's
stealth-check/server.py serves a copy of stealth-check/www plus www-extra/ (probe-only pages) on port 8786 and logs
every GET (path, wall ms); a URL holding `nostore` is answered after 2 s with Cache-Control: no-store. back.html's
"Next page" sets a cookie, so Chrome evicts a no-store page from its back/forward cache (and must fetch it again on
back); "Next page, no cookie" is the control. With --slow17, one more scenario on a second server (127.0.0.1:8787)
that answers its page after 17 s, past abx's 15 s CDP timeout. Kills Chrome and the servers at the end. One JSON line
per run.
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
PORT, WEB, WEB17 = 9346, 8786, 8787
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"r171-{LABEL}-"))
HDRLOG = RUN / "headers.jsonl"
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "r171"}
BASE = f"http://127.0.0.1:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")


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


def scenario(name, start, link, i, second=None, count=None):
    """open `start`, then click `link` (or open `second`), then back; back must print `start`'s url."""
    o, _ = abx("open", start)
    if second:
        c, _ = abx("open", second)
    else:
        s, _ = abx("snapshot")
        c, _ = abx("click", ref(s.stdout, "link", link))
    b, secs = abx("back")
    emit({"scenario": name, "run": i, "exits": [o.returncode, c.returncode, b.returncode],
          "went_to": url_line(c.stdout), "back_line1": b.stdout.split("\n", 1)[0], "back_url_line": url_line(b.stdout),
          "want": f"url={start} title=...", "back_reports_previous_page": (url_line(b.stdout) or "").startswith(f"url={start} title="),
          "back_secs": round(secs, 2), "server_gets_of_previous_page": count() if count else gets(start[len(BASE):]),
          "back_stdout": b.stdout})


HITS17 = []


class Slow17(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        HITS17.append(self.path)
        time.sleep(17)
        body = f'<!doctype html><title>Back test</title><a href="{BASE}/back.html?next">Next page</a>'.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
for extra in (HERE / "www-extra").glob("*"):
    shutil.copy(extra, www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(RUN / "probe.jsonl"),
                        str(WEB), str(HDRLOG)])
try:
    time.sleep(1)
    for i in range(1, 4):
        scenario("slow no-store previous page; next page sets a cookie, so Chrome fetches it again",
                 f"{BASE}/back.html?nostore&run={i}", "Next page", i)
        scenario("control: slow no-store previous page; next page sets no cookie (back/forward cache)",
                 f"{BASE}/back.html?nostore&ctl&run={i}", "Next page, no cookie", i)
        scenario("fast previous page (back/forward cache)", f"{BASE}/back.html?run={i}", "Next page", i)
        scenario("same-document back (#hash)", f"{BASE}/back.html?hash&run={i}", "Same-page link", i)
        scenario("cross-site: slow localhost page (failed WebSocket: not cached), then open 127.0.0.1",
                 f"http://localhost:{WEB}/backws.html?nostore&ws&run={i}", None, i, second=f"{BASE}/back.html?next",
                 count=lambda i=i: gets(f"/backws.html?nostore&ws&run={i}"))
    if "--slow17" in sys.argv:
        s17 = http.server.ThreadingHTTPServer(("127.0.0.1", WEB17), Slow17)
        threading.Thread(target=s17.serve_forever, daemon=True).start()
        scenario("previous page answers after 17 s (past the 15 s CDP timeout)", f"http://127.0.0.1:{WEB17}/slow17",
                 "Next page", 1, count=lambda: len(HITS17))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
