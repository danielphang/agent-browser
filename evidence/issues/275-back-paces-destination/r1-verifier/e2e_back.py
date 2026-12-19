"""#275 verifier: `abx back` and 429 holds, end to end, for one abx tree (argv[1]: main export or the branch worktree).

The real abx CLI against a throwaway headless Chrome (port 9343, temp profile, never 9222) and a local server on
127.0.0.1 and ::1 port 8793. Pacing ON. Paced local sites: x.localhost / y.localhost / [::1] (127.0.0.1 and plain
localhost are pace-exempt). /busy always answers 429 with Cache-Control: no-store (as rate limiters send it); every
other path answers 200. Prints each command's exit, stdout, stderr, the server's document hits and pacing.json.

  D  first entry: a fresh agent tab's first page, then `back` (does the tab have an about:blank entry before it?)
  A  leaving a held site: x.localhost/list -> [::1]/busy (429, hold) -> ABX_MAX_WAIT=5 back
  B  back into a held site, over ABX_MAX_WAIT: y.localhost/busy (429) -> x.localhost/list2 -> ABX_MAX_WAIT=5 back
  C  back into a held site under the default limit: z.localhost/busy (429) -> x.localhost/list3 -> back, killed
     after 6 s (does it wait, and name the site?)
"""
import http.server, json, os, pathlib, signal, socket, subprocess, sys, tempfile, threading, time

ROOT = pathlib.Path(sys.argv[1]).resolve()
PORT, WEB = 9343, 8793
RUN = pathlib.Path(tempfile.mkdtemp(prefix="v275-"))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_HOME": str(RUN / "home"), "ABX_AGENT": "v275"}
HITS, T0 = [], time.time()


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append((round(time.time() - T0, 1), self.headers.get("Host"), self.path))
        busy = self.path.startswith("/busy")
        self.send_response(429 if busy else 200)
        if busy:
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<title>busy</title><p>Too many requests</p>" if busy else b"<title>list</title><p>list</p>")

    def log_message(self, *a): pass


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


def argv(*a):
    return ["uv", "run", "--project", str(ROOT / "abx"), "--frozen", "abx", *a]


def abx(*a, **env):
    t = time.time()
    p = subprocess.run(argv(*a), env=ENV | env, capture_output=True, text=True, timeout=300, cwd=ROOT)
    print(f"$ {' '.join(f'{k}={v}' for k, v in env.items())} abx {' '.join(a)}   "
          f"[exit {p.returncode}, {time.time() - t:.1f}s, t={t - T0:.1f}s]")
    for l in p.stdout.strip().splitlines(): print("   out:", l)
    for l in p.stderr.strip().splitlines(): print("   err:", l)
    return p


def pacing():
    st = json.loads((RUN / "home" / "pacing.json").read_text()); now = time.time()
    return {"next (s from now)": {d: round(t - now) for d, t in st["next"].items()}, "backoff": st.get("backoff")}


def show(label=""):
    print(f"   pacing.json{label}:", pacing())
    print("   server hits:", HITS)


def back_rows():
    rows = [json.loads(l) for f in (RUN / "home" / "runs").glob("*/actions.jsonl") for l in f.read_text().splitlines()]
    return [{k: r.get(k) for k in ("command", "domain", "waited_s", "result", "url", "status")} for r in rows
            if r["command"] == "back"]


srvs = [http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H), V6(("::1", WEB), H)]
for s in srvs: threading.Thread(target=s.serve_forever, daemon=True).start()
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                           "--no-default-browser-check", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(3)
    print("tree:", ROOT, "rev:", subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                                                capture_output=True, text=True).stdout.strip() or "(export, see header)")
    print("\n# D. the agent tab's first page, then back")
    abx("open", f"http://x.localhost:{WEB}/first")
    abx("back")
    show()

    print("\n# A. leaving a held site: back from [::1]/busy (held) to x.localhost/list (free)")
    abx("open", f"http://x.localhost:{WEB}/list")
    abx("open", f"http://[::1]:{WEB}/busy")
    show(" before back")
    n = len(HITS)
    abx("back", ABX_MAX_WAIT="5")
    print("   server hits during back:", HITS[n:])
    show(" after back")

    print("\n# B. back into a held site over ABX_MAX_WAIT: y.localhost/busy (held) <- x.localhost/list2")
    abx("open", f"http://y.localhost:{WEB}/busy")
    abx("open", f"http://x.localhost:{WEB}/list2")
    show(" before back")
    n = len(HITS)
    abx("back", ABX_MAX_WAIT="5")
    print("   server hits during back:", HITS[n:])
    show(" after back")

    print("\n# C. back into a held site under the default ABX_MAX_WAIT: z.localhost/busy (held) <- x.localhost/list3, "
          "killed after 6 s")
    abx("open", f"http://z.localhost:{WEB}/busy")
    abx("open", f"http://x.localhost:{WEB}/list3")
    show(" before back")
    n = len(HITS)
    t = time.time()
    p = subprocess.Popen(argv("back"), env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT,
                         start_new_session=True)
    time.sleep(6)
    running = p.poll() is None
    if running:
        os.killpg(p.pid, signal.SIGKILL)
    out, err = p.communicate()
    print(f"$ abx back   [running at 6 s: {running}; exit {p.returncode}; t={t - T0:.1f}s]")
    for l in out.strip().splitlines(): print("   out:", l)
    for l in err.strip().splitlines(): print("   err:", l)
    print("   server hits during back:", HITS[n:])
    show()

    print("\n# actions.jsonl rows for back:")
    for r in back_rows(): print("  ", r)
finally:
    chrome.terminate()
    try: chrome.wait(5)
    except Exception: chrome.kill()
    for s in srvs: s.shutdown()
