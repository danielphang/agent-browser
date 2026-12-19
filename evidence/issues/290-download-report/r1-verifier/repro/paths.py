"""#290 verifier r1: download paths the unit and integration checks do not drive, run with one abx project's code on
its own throwaway Chrome, so main and the branch can be compared step by step.

uv run --project abx python evidence/issues/290-download-report/r1-verifier/repro/paths.py <abx project dir> <label>

Own local server on 8871, Chrome on 9361 launched by abx with a scratch profile whose Preferences send downloads to
<run>/downloads. Never 9222, never ~/Downloads (its statement*/slow*/trickle* files are compared before and after).
"""
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PROJECT, LABEL = Path(sys.argv[1]).resolve(), sys.argv[2]
TAIL = sys.argv[3:] == ["tail"]  # run only V1 and V9-V12 (a rerun after the frame-ref regex fix)
PORT, WEB = 9361, 8871
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.gettempdir()) / "abx-290-verify" / f"{LABEL}-{time.strftime('%H%M%S')}"
PROFILE, HOME, DL = RUN / "profile", RUN / "home", RUN / "downloads"
for d in (PROFILE / "Default", HOME, DL):
    d.mkdir(parents=True, exist_ok=True)
(PROFILE / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(DL), "prompt_for_download": False}}))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="v1")
TWO_JS = ("for(const n of ['a.csv','b.csv']){const a=document.createElement('a');a.href='statement.csv?n='+n;"
          "a.download=n;document.body.append(a);a.click()}")
PAGE = (f"<!doctype html><title>Downloads</title><h1>Downloads</h1>"
        f"<p><a href=statement.csv>Download statement</a></p>"
        f"<p><a href='slow.csv?d=8'>Slow eight</a></p>"
        f"<p><a href='slow.csv?d=14'>Slow fourteen</a></p>"
        f"<p><a href='slow.csv?d=25'>Slow twentyfive</a></p>"
        f"<p><a href=broken.csv>Broken statement</a></p>"
        f"<p><a href=trickle.csv>Trickle statement</a></p>"
        f"<p><a href=page2.html download=notes.html>Save page two</a></p>"
        f"<p><button onclick=\"{TWO_JS}\">Two files</button></p>"
        f"<p><a href=page2.html>Page two</a></p>"
        f"<iframe src=frame-dl.html width=400 height=80></iframe>").encode()
FRAME = b"<!doctype html><title>Frame</title><a href=statement.csv>Frame statement</a>"
HITS = []
SERVED = []  # (time, path) when a slow.csv answer was sent
CSV = b"date,amount\n2026-12-01,42\n"


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        HITS.append((time.time(), u.path))
        if u.path in ("/statement.csv", "/slow.csv"):
            if u.path == "/slow.csv":
                time.sleep(float(parse_qs(u.query)["d"][0]))
            self.head(200, "text/csv", len(CSV), attachment=True)
            self.wfile.write(CSV)
            SERVED.append((time.time(), self.path))
        elif u.path == "/broken.csv":  # promises 10000 bytes, sends 26, closes: an interrupted download
            self.head(200, "text/csv", 10000, attachment=True)
            self.wfile.write(CSV)
            self.wfile.flush()
            self.close_connection = True
        elif u.path == "/trickle.csv":  # 2600 bytes at 100 B/s: still arriving after the 15 s wait
            self.head(200, "text/csv", 2600, attachment=True)
            for _ in range(26):
                self.wfile.write(b"x" * 99 + b"\n")
                self.wfile.flush()
                time.sleep(1)
        else:
            body = {"/dl.html": PAGE, "/frame-dl.html": FRAME,
                    "/page2.html": b"<title>Page two</title><h1>Page two</h1>"}.get(u.path, b"<title>404</title>")
            self.head(200, "text/html", len(body))
            self.wfile.write(body)

    def head(self, code, ctype, length, attachment=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        if attachment:
            self.send_header("Content-Disposition", "attachment")
        self.end_headers()

    def log_message(self, *a):
        pass


def abx(*a, agent="v1"):
    p = subprocess.run(["uv", "run", "--project", str(PROJECT), "abx", *a], env=dict(ENV, ABX_AGENT=agent),
                       capture_output=True, text=True, timeout=180)
    return p.returncode, p.stdout.strip() + (("\n  stderr: " + p.stderr.strip()[-300:]) if p.stderr.strip() else "")


def ref(out, name):
    return re.search(r"\[((?:f\d+)?e\d+)\]", next(ln for ln in out.splitlines() if f'"{name}"' in ln)).group(1)


def watched():
    return sorted(p.name for p in Path("~/Downloads").expanduser().iterdir()
                  if p.name.startswith(("statement", "slow", "trickle", "broken", "notes", "a.csv", "b.csv")))


def show(label, argv, code, out, secs, t0):
    print(f"[{LABEL}] {label}: abx {' '.join(argv)} -> exit {code} ({secs:.1f}s)")
    for ln in out.splitlines():
        if not ln.startswith("- ") and not ln.startswith("screenshot:"):
            print(f"    {ln}")
    hits = [(round(t - t0, 1), p) for t, p in HITS if t >= t0 and p.endswith((".csv", ".html")) and p != "/dl.html"
            and p != "/frame-dl.html"]
    print(f"    requests since step start (s after start, path): {hits}")


def step(label, *argv, settle=0.0, agent="v1"):
    files, t0 = set(os.listdir(DL)), time.time()
    code, out = abx(*argv, agent=agent)
    secs = time.time() - t0
    show(label, argv, code, out, secs, t0)
    time.sleep(settle)
    new = sorted(set(os.listdir(DL)) - files)
    print(f"    new files in run download folder={new}" + (f" (listed after a further {settle:g}s)" if settle else ""),
          flush=True)
    return code, out


def snap():
    return abx("snapshot")[1]


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    before = watched()
    print(f"[{LABEL}] abx project {PROJECT}; run dir {RUN}; ~/Downloads watched names before: {before}")
    try:
        abx("open", BASE + "/dl.html")
        s = snap()
        step("V1 click a link to an attachment (baseline)", "click", ref(s, "Download statement"))
        if not TAIL:
            middle_steps()
        step("V9 click a link to the attachment inside a same-origin iframe", "click", ref(snap(), "Frame statement"),
             settle=1)
        step("V10 a new agent's first command opens the attachment URL (fresh tab)", "open", BASE + "/statement.csv",
             agent="v2", settle=1)
        step("V11 open an attachment URL the server answers after 25 s", "open", BASE + "/slow.csv?d=25", settle=2)
        step("V12 click a plain link (regression)", "click", ref(snap(), "Page two"))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        after = watched()
        print(f"[{LABEL}] ~/Downloads watched names after: {after} (unchanged: {after == before}); "
              f"run download folder: {sorted(os.listdir(DL))}")


def middle_steps():
        step("V2 click an attachment the server answers after 8 s", "click", ref(snap(), "Slow eight"), settle=1)
        step("V3 click an attachment the server answers after 14 s", "click", ref(snap(), "Slow fourteen"), settle=1)
        # V4: a late download. The click returns before the server answers; acts that follow on the same page (hover,
        # which neither navigates nor downloads) run until the file has arrived. Which command reports it?
        s = snap()
        plain = ref(s, "Page two")
        t4 = time.time()
        code, out = step("V4a click an attachment the server answers after 25 s", "click", ref(s, "Slow twentyfive"))
        served, n = len(SERVED), 0
        t_end = time.time() + 40
        while time.time() < t_end and (len(SERVED) == served or time.time() < SERVED[-1][0] + 2):
            n += 1
            step(f"V4b.{n} hover a plain link (no download) while the 25 s attachment is pending", "hover", plain)
        print(f"    slow.csv?d=25 answered at {SERVED[-1][0] - t4:.1f}s after V4a started" if len(SERVED) > served
              else "    slow.csv?d=25 not answered")
        time.sleep(3)
        step("V4c hover the plain link again after the file arrived", "hover", plain, settle=1)
        step("V5 click an attachment whose connection closes after 26 of 10000 bytes", "click",
             ref(snap(), "Broken statement"), settle=2)
        step("V6 click an attachment that trickles in over 26 s", "click", ref(snap(), "Trickle statement"), settle=13)
        step("V7 click <a download=notes.html> to an HTML page", "click", ref(snap(), "Save page two"), settle=1)
        step("V8 click a button whose script downloads two files", "click", ref(snap(), "Two files"), settle=2)


if __name__ == "__main__":
    main()
