"""#171 loop 6 verifier: does comparing the URL of Chrome's current entry (326d8077) end the wait early when the
back's own request is redirected before it commits? `abx back` through the real CLI on local pages.

Usage: python3 repro_redirect.py <abx project dir> <label> <out.txt>
Throwaway Chrome on CDP 9342 (ABX_PACE=0), a local server on 8795:
  /s?t=T   first GET: a no-store page with a "Next" link to /l?t=T. Every later GET (the back): 302 to /s2?t=T at once.
  /s2?t=T  answered after 2 s, no-store.
  /l?t=T   the page the back leaves; it sets a cookie, so Chrome does not serve the no-store /s from the
           back/forward cache and fetches it again (as stealth-check/www/back.html's "Next page" does).
The back goes to /s, Chrome follows the redirect and commits /s2 about 2 s later. Expected: url=.../s2?t=T.
Variant "frame" (argv[4]): /l?t=T&frame also embeds /f from http://localhost:8795 (a cross-site frame) whose
beforeunload holds that frame 1.5 s, as stealth-check/www/backframe.html does (V1): Chrome sends the request for /s
only after it, while /l stays live and answers. Then the redirect lands while back's wait is running.
Three runs. Kills Chrome and the server at the end."""
import http.server
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import time

TREE, LABEL, OUT = sys.argv[1:4]
FRAME = sys.argv[4:5] == ["frame"]
ROOT = pathlib.Path(__file__).resolve().parents[4]
PORT, WEB = 9342, 8795
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"v4-171-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "v4171"}
BASE = f"http://127.0.0.1:{WEB}"
HITS = []


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def page(self, title, body, cookie=False):
        b = f"<!doctype html><meta charset=utf-8><title>{title}</title><body><h1>{title}</h1>{body}".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"v4171={time.time()}; Path=/")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        HITS.append((round(time.time(), 2), self.path))
        path, _, q = self.path.partition("?")
        if path == "/s":
            if sum(1 for _, p in HITS if p == self.path) > 1:
                self.send_response(302)
                self.send_header("Location", f"/s2?{q}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            return self.page("Start", f'<p><a href="/l?{q}">Next</a></p>')
        if path == "/s2":
            time.sleep(2)
            return self.page("Start two", "<p>after the redirect</p>")
        if path == "/l":
            frame = ""
            if "frame" in q:
                frame = f'<iframe src="http://localhost:{WEB}/f"></iframe>'
            return self.page("Left", "<p>the page the back leaves</p>" + frame, cookie=True)
        if path == "/f":
            return self.page("Frame", "<script>addEventListener('beforeunload', () => "
                             "{ const t0 = Date.now(); while (Date.now() - t0 < 1500) {} });</script>")
        self.send_error(404)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
out = open(OUT, "w")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    secs = time.time() - t0
    out.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
              f"--- stderr\n{p.stderr}\n")
    out.flush()
    return p, secs


try:
    out.write(f"# tree {TREE} ({LABEL}); Chrome CDP {PORT}, web {WEB}, run dir {RUN}\n")
    for i in (1, 2, 3):
        t = f"{LABEL}{i}" + ("&frame" if FRAME else "")
        abx("open", f"{BASE}/s?t={t}")
        s, _ = abx("snapshot")
        ref = next((m.group(1) for ln in s.stdout.splitlines() if '"Next"' in ln
                    for m in [re.search(r"\[(e\d+)\]", ln)] if m), "e0")
        abx("click", ref)
        b, secs = abx("back")
        url = next((ln for ln in b.stdout.splitlines() if ln.startswith("url=")), "")
        time.sleep(3)
        w, _ = abx("snapshot")
        where = (w.stdout.splitlines() + ["", ""])[1]
        out.write(f"RESULT redirect{'-frame' if FRAME else ''} run {i}: exit {b.returncode}, back {secs:.2f}s, {url!r}, tab after 3 s: {where!r}\n")
    out.write("HITS " + repr(HITS) + "\n")
finally:
    subprocess.run(["pkill", "-f", f"remote-debugging-port={PORT}"])
    srv.shutdown()
    out.close()
