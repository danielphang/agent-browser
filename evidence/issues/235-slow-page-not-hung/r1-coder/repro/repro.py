"""#235 main-vs-branch repro: the issue's flows through the real CLI, once per abx tree, on local pages.

Usage: python3 repro.py <abx project dir> <label> <out.jsonl> [segments]
segments: comma list of issue,comment1,comment4,never,control (the default, the run of repro-main/-branch.jsonl) and
open33 (`open` of the 33 s page and `wait` in a fresh agent's window, so no earlier hold carries into it).
abx launches a throwaway Chrome on 9558 (ABX_PROFILE in a temp dir, ABX_PACE=0, agent r235). A local server on
127.0.0.1:8896 serves /start (links to /slow17), /slow17 (answers after 17 s, no-store, links to /next), /next (sets a
cookie, so Chrome drops /slow17 from its back/forward cache and `back` must fetch it again), /start35 (links to
/slow35, answering after 35 s), /slow33 (33 s), /never (answers after 600 s: not within the run) and /alert (a page
that alerts 4 s after it loads, with no act running).
Every GET is logged. One JSON line per command, the full transcript next to the out file. Kills Chrome and the server.
"""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time

TREE, LABEL, OUT = sys.argv[1:4]
SEGMENTS = (sys.argv[4] if len(sys.argv) > 4 else "issue,comment1,comment4,never,control").split(",")
PORT, WEB = 9558, 8896
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"r235-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "r235"}
SITE = f"http://127.0.0.1:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
HITS = []


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        HITS.append((round(time.time(), 3), self.path))
        secs = {"/slow17": 17, "/slow33": 33, "/slow35": 35, "/never": 600}.get(self.path, 0)
        time.sleep(secs)
        link = {"/start": ("/slow17", "Slow page"), "/slow17": ("/next", "Next page"),
                "/start35": ("/slow35", "Slower page")}.get(self.path)
        body = (f"<!doctype html><title>{self.path}</title><p>took {secs} s</p>"
                + (f'<a href="{link[0]}">{link[1]}</a>' if link else "")
                + ("<script>setTimeout(() => alert('from the page'), 4000)</script>" if self.path == "/alert" else ""))
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        if self.path == "/next":
            self.send_header("Set-Cookie", f"seen={time.time()}")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


def abx(step, *a, agent="r235"):
    """One abx command; each segment of the run uses its own agent (its own window), so a tab left loading or with an
    alert up does not carry into the next segment."""
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=dict(ENV, ABX_AGENT=agent),
                           capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 180 s")
    secs = round(time.time() - t0, 2)
    with TRANSCRIPT.open("a") as f:
        f.write(f"[{LABEL}] {step} (agent {agent})\n$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    row = {"tree": LABEL, "step": step, "agent": agent, "argv": list(a), "exit": p.returncode, "secs": secs,
           "line1": p.stdout.split("\n", 1)[0], "url_line": next((l for l in p.stdout.splitlines()
                                                                  if l.startswith("url=")), None),
           "settle_timeout": "settle: timeout" in p.stdout}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")
    return p


def ref(snap, name):
    line = next((l for l in snap.splitlines() if l.strip().startswith(f'- link "{name}" [e')), "[e0]")
    return line.split("[")[-1].split("]")[0]


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    if "issue" in SEGMENTS:
        abx("issue flow: open the start page", "open", SITE + "/start")
        s = abx("issue flow: snapshot", "snapshot")
        abx("issue flow: click the link to a page that answers after 17 s", "click", ref(s.stdout, "Slow page"))
        s = abx("issue flow: snapshot", "snapshot")
        abx("issue flow: click the next page (sets a cookie)", "click", ref(s.stdout, "Next page"))
        abx("issue flow: back to the 17 s page (fetched again)", "back")
    if "comment1" in SEGMENTS:
        abx("comment 1: open a start page", "open", SITE + "/start35")
        s = abx("comment 1: snapshot", "snapshot")
        abx("comment 1: click the link to a page that answers after 35 s", "click", ref(s.stdout, "Slower page"))
    if "comment4" in SEGMENTS:
        abx("comment 4: open a page that answers after 33 s (past open's 30 s)", "open", SITE + "/slow33")
        abx("comment 2: wait for its text", "wait", "--text", "took 33 s", "--timeout", "60")
    if "open33" in SEGMENTS:
        abx("comment 4, fresh window: open a page that answers after 33 s (past open's 30 s)", "open",
            SITE + "/slow33", agent="open33")
        abx("comment 2, fresh window: wait for its text", "wait", "--text", "took 33 s", "--timeout", "60",
            agent="open33")
    if "never" in SEGMENTS:
        abx("never: open a page whose site does not answer within the run", "open", SITE + "/never", agent="never")
        abx("never: wait 5 s for text while it is still loading (how long past its timeout?)", "wait", "--text", "x",
            "--timeout", "5", agent="never")
        abx("never: open another page while it is still loading (can the agent leave?)", "open", SITE + "/start",
            agent="never")
    if "control" in SEGMENTS:
        abx("control: open a page that alerts 4 s after it loads", "open", SITE + "/alert", agent="control")
        abx("control: wait while the alert is up (no act: abx does not answer it)", "wait", "--text", "never there",
            "--timeout", "8", agent="control")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    with open(OUT, "a") as f:
        f.write(json.dumps({"tree": LABEL, "server_gets": HITS}) + "\n")
    print(f"run dir: {RUN}; server GETs: {HITS}")
