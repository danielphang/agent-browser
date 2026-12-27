"""#171 c2 coder: `abx back` through the real CLI on local pages, once per abx tree (main, branch before, branch after).

Usage: python3 repro_c2.py <abx project dir> <label> <out.jsonl> [scenario letters, default all]
Throwaway Chrome on CDP 9343 (ABX_PACE=0), this worktree's stealth-check/server.py on 8793 serving a copy of
stealth-check/www (every GET logged), and a second server on 8794 for the pages below. Each scenario runs twice; each
run opens its own start page, makes one history entry, then runs `abx back`, which must print the start page's url=.
  A  the issue's route: back.html?nostore (2 s, no-store), click "Next page" (sets a cookie, so Chrome fetches S again).
  V  V1: back.html?nostore, then open backframe.html (a cross-site iframe whose beforeunload holds that frame 1.5 s).
  H  normal origin, same document: back.html, click its "Same-page link" (#below).
  P  RV2-1: an http page sent with `Content-Security-Policy: sandbox allow-scripts` (opaque origin), click its #below
     link: a same-document back where navigation.currentEntry is null and performance.timeOrigin stays.
  Q  the same opaque-origin page, click a button that runs history.pushState(null, '', location.href): a same-document
     back to an entry with the same URL.
  F  normal origin: a page whose iframe the agent navigates (click a link inside it): the back moves only the iframe,
     so the page's own document and entry stay.
  R  a sign-in page (no-store) whose "Sign in" link goes to an account page that sets a cookie; on the back Chrome
     fetches the sign-in page again and the server sends the signed-in user on (302) to the account page, so the back
     lands on a new document at the URL it left. `abx back` must print the account page's url=.
One JSON line per run; a transcript of every command next to OUT. Kills Chrome and the servers at the end.
"""
import http.server
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

TREE, LABEL, OUT = sys.argv[1:4]
ONLY = sys.argv[4] if len(sys.argv) > 4 else "AVHPQFR"
ROOT = pathlib.Path(__file__).resolve().parents[4]
PORT, WEB, EXTRA = 9343, 8793, 8794
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"c2-171-{LABEL}-"))
HDRLOG, POSTLOG = RUN / "headers.jsonl", RUN / "probe.jsonl"
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "c2171"}
BASE, XBASE = f"http://127.0.0.1:{WEB}", f"http://127.0.0.1:{EXTRA}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
LOGINS = []
PAGES = {
    "/sb": (True, '<!doctype html><title>Sandboxed</title><p><a href="#below">Same-page link</a></p>'
                  '<p id=below style="margin-top:1200px">Below</p>'),
    "/sbpush": (True, '<!doctype html><title>Sandboxed push</title><p id=out>not pushed</p>'
                      '<button onclick="try { history.pushState(null, \'\', location.href); out.textContent = '
                      '\'pushed, history.length \' + history.length } catch (e) { out.textContent = \'push failed: \' '
                      '+ e.name }">Push same URL</button>'),
    "/fr": (False, '<!doctype html><title>Frame host</title><h1>Frame host</h1>'
                   '<iframe src="/fa" width=500 height=200></iframe>'),
    "/fa": (False, '<!doctype html><title>Frame A</title><p>FRAME-A</p><p><a href="/fb">Frame next</a></p>'),
    "/fb": (False, '<!doctype html><title>Frame B</title><p>FRAME-B</p>'),
}


class Extra(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path, _, tag = self.path.partition("?c2=")
        if path in ("/lg", "/acct"):
            return self.sign_in(path, tag)
        sandboxed, body = PAGES.get(self.path.split("?")[0], (False, None))
        if body is None:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        if sandboxed:
            self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        self.end_headers()
        self.wfile.write(body.encode())

    def sign_in(self, path, tag):
        signed = f"signed171{tag}=1" in self.headers.get("Cookie", "")
        LOGINS.append({"path": self.path, "signed_in": signed})
        self.send_response(302 if path == "/lg" and signed else 200)
        if path == "/lg" and signed:
            self.send_header("Location", f"/acct?c2={tag}")
        if path == "/acct":
            self.send_header("Set-Cookie", f"signed171{tag}=1; Path=/")
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b'<!doctype html><title>Account</title><p>ACCOUNT</p>' if path == "/acct" else
                         f'<!doctype html><title>Sign in</title><p><a href="/acct?c2={tag}">Sign in</a></p>'.encode())

    def log_message(self, *a):
        pass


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
    m = re.search(rf'- {role} "{re.escape(name)}".*?\[((?:f\d+)?e\d+)\]', snap)
    return m.group(1) if m else "e0"


def url_line(out):
    return next((ln for ln in out.splitlines() if ln.startswith("url=")), "")


def gets(path):
    return sum(json.loads(ln)["path"] == path for ln in HDRLOG.read_text().splitlines())


def emit(row):
    row = {"tree": LABEL, **row}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")


def run(name, i, start, step, want=None):
    if name[0] not in ONLY:
        return
    o, _ = abx("open", start)
    c = step()
    after_step, _ = abx("text")
    b, secs = abx("back")
    t, _ = abx("text")
    line, want = url_line(b.stdout), want or start
    emit({"scenario": name, "run": i, "exits": [o.returncode, c.returncode, b.returncode], "went_to": url_line(c.stdout),
          "back_url_line": line, "want": want, "right_url": line.startswith(f"url={want} title=") and b.returncode == 0,
          "back_secs": round(secs, 2), "gets_of_start": gets(start[len(BASE):]) if start.startswith(BASE) else None,
          "text_after_step_tail": after_step.stdout.strip()[-120:], "text_after_back_tail": t.stdout.strip()[-120:],
          "sign_in_gets": [g for g in LOGINS if g["path"].endswith(f"={name[0]}{i}")] if name[0] == "R" else None,
          "back_stdout": b.stdout, "back_stderr": b.stderr[-300:]})


def click(role, name):
    def step():
        s, _ = abx("snapshot")
        return abx("click", ref(s.stdout, role, name))[0]
    return step


def open_(url):
    return lambda: abx("open", url)[0]


www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(POSTLOG), str(WEB),
                        str(HDRLOG)])
extra = http.server.ThreadingHTTPServer(("127.0.0.1", EXTRA), Extra)
threading.Thread(target=extra.serve_forever, daemon=True).start()
try:
    time.sleep(1)
    for i in range(1, 3):
        run("A: issue route, no-store S fetched again", i, f"{BASE}/back.html?nostore&c2=A{i}", click("link", "Next page"))
        run("V: V1, cross-site iframe beforeunload 1.5 s", i, f"{BASE}/back.html?nostore&c2=V{i}",
            open_(f"{BASE}/backframe.html"))
        run("H: normal origin #hash", i, f"{BASE}/back.html?c2=H{i}", click("link", "Same-page link"))
        run("P: RV2-1, CSP sandbox (opaque origin) #hash", i, f"{XBASE}/sb?c2=P{i}", click("link", "Same-page link"))
        run("Q: CSP sandbox (opaque origin) pushState same URL", i, f"{XBASE}/sbpush?c2=Q{i}",
            click("button", "Push same URL"))
        run("F: a click in an iframe, back moves only the iframe", i, f"{XBASE}/fr?c2=F{i}", click("link", "Frame next"))
        run("R: back to a sign-in page that sends the signed-in user on to the page left", i, f"{XBASE}/lg?c2=R{i}",
            click("link", "Sign in"), want=f"{XBASE}/acct?c2=R{i}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    extra.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
