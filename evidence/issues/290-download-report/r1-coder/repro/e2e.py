"""#290 main-vs-branch run: the same download steps with one abx project's code on its own throwaway Chrome.

uv run --project abx python evidence/issues/290-download-report/r1-coder/repro/e2e.py <abx project dir> <label>

Own server on 8863, Chrome on 9347 launched by abx with a scratch profile whose Preferences send downloads to
<run>/downloads. Never 9222, never ~/Downloads (its statement* files are compared before and after).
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

PROJECT, LABEL = Path(sys.argv[1]).resolve(), sys.argv[2]
PORT, WEB = 9347, 8863
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.gettempdir()) / "abx-290-e2e" / f"{LABEL}-{time.strftime('%H%M%S')}"
PROFILE, HOME, DL = RUN / "profile", RUN / "home", RUN / "downloads"
for d in (PROFILE / "Default", HOME, DL):
    d.mkdir(parents=True, exist_ok=True)
(PROFILE / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(DL), "prompt_for_download": False}}))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="e2e")
PAGE = (b"<!doctype html><title>Downloads</title><h1>Downloads</h1>"
        b"<p><a href=statement.csv>Download statement</a></p>"
        b"<p><a href=statement.csv target=_blank>Statement in a new tab</a></p>"
        b"<p><a href=empty.txt>No content</a></p>"
        b"<p><a href=slow.csv>Slow statement</a></p>"
        b"<p><a href=page2.html>Page two</a></p>")
HITS = []


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        HITS.append(path)
        if path in ("/statement.csv", "/slow.csv"):
            if path == "/slow.csv":
                time.sleep(3)
            body = b"date,amount\n2026-12-01,42\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/csv")
            self.send_header("Content-Disposition", "attachment")
        elif path == "/empty.txt":
            self.send_response(204)
            self.end_headers()
            return
        else:
            body = {"/dl.html": PAGE, "/page2.html": b"<title>Page two</title><h1>Page two</h1>"}.get(path,
                                                                                                b"<title>404</title>")
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJECT), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    return p.returncode, p.stdout.strip()


def ref(out, name):
    return re.search(r"\[(e\d+)\]", next(ln for ln in out.splitlines() if f'"{name}"' in ln)).group(1)


def user_downloads():
    return sorted(p.name for p in Path("~/Downloads").expanduser().iterdir() if p.name.startswith("statement"))


def step(label, *argv, path=None, wait=0.0):
    files, hits, t = set(os.listdir(DL)), len(HITS), time.monotonic()
    code, out = abx(*argv)
    secs = time.monotonic() - t
    time.sleep(wait)
    new = sorted(set(os.listdir(DL)) - files)
    gets = HITS[hits:].count(path) if path else None
    print(f"[{LABEL}] {label}: abx {' '.join(argv)} -> exit {code} ({secs:.1f}s)")
    for ln in out.splitlines():
        if not ln.startswith("- ") and not ln.startswith("screenshot:"):
            print(f"    {ln}")
    print(f"    new files={new}" + (f" GETs of {path}={gets}" if path else "") +
          (f" (listed after a further {wait:g}s)" if wait else ""), flush=True)
    return code, out


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    before = user_downloads()
    print(f"[{LABEL}] abx project {PROJECT}; run dir {RUN}; ~/Downloads statement* before: {before}")
    try:
        abx("open", BASE + "/dl.html")
        _, s = abx("snapshot")
        step("S1 click a link to an attachment", "click", ref(s, "Download statement"), path="/statement.csv")
        step("S2 open the attachment URL", "open", BASE + "/statement.csv", path="/statement.csv")
        _, s = abx("snapshot")
        step("S3 click a target=_blank link to the attachment", "click", ref(s, "Statement in a new tab"),
             path="/statement.csv")
        _, s = abx("snapshot")
        step("S4 click a link answered 204", "click", ref(s, "No content"), path="/empty.txt")
        step("S5 open a URL answered 204", "open", BASE + "/empty.txt", path="/empty.txt")
        abx("open", BASE + "/dl.html")
        _, s = abx("snapshot")
        step("S6 click a link to an attachment the server sends after 3 s", "click", ref(s, "Slow statement"),
             path="/slow.csv", wait=4)
        step("S7 open that slow attachment URL", "open", BASE + "/slow.csv", path="/slow.csv")
        _, s = abx("snapshot")
        step("S8 click a plain link (regression)", "click", ref(s, "Page two"), path="/page2.html")
        step("S9 open a plain page (regression)", "open", BASE + "/dl.html", path="/dl.html")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        after = user_downloads()
        print(f"[{LABEL}] ~/Downloads statement* after: {after} (unchanged: {after == before}); "
              f"run download folder: {sorted(os.listdir(DL))}")


if __name__ == "__main__":
    main()
