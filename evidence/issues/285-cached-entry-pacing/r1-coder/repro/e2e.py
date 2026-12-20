"""#285 end to end: the real abx CLI of the tree given as argv[1] against a throwaway headless Chrome (port 9348,
profile in a temp dir, pointed at by ABX_PORT alone) and local servers on 127.0.0.1/[::1]:8842. Pacing ON.
[::1] is paced; x.localhost is paced too. The hold on ::1 is lifted by hand (pacing.json next) before each `back`, as if
it had run out, so the back runs at once and only its own effect on pacing.json shows."""
import http.server, json, os, pathlib, socket, subprocess, sys, tempfile, threading, time

ROOT = pathlib.Path(sys.argv[1])
PORT, WEB = 9348, 8842
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i285-e2e-"))
HOME = RUN / "home"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_HOME": str(HOME), "ABX_AGENT": "i285"}
HITS, T0 = [], time.time()

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.path)
        p = self.path
        if p.startswith("/empty"):
            self.send_response(429); self.send_header("Content-Length", "0"); self.send_header("Cache-Control", "no-store")
            self.end_headers(); return
        busy = p.startswith("/busy")
        self.send_response(429 if busy else 200)
        self.send_header("Content-Type", "text/html")
        if "-ns" in p: self.send_header("Cache-Control", "no-store")
        self.end_headers()
        body = b"<title>Too Many Requests</title><p>slow down</p>" if busy else b"<title>list</title><p>list page</p>"
        if "jsback" in p: body += b"<button onclick='history.back()'>Go back</button>"
        self.wfile.write(body)
    def log_message(self, *a): pass

class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6

def abx(*a, **env):
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a],
                       env=ENV | env, capture_output=True, text=True, timeout=300, cwd=ROOT)
    print(f"$ abx {' '.join(a)}   [exit {p.returncode}, {time.time() - t:.1f}s]")
    for l in p.stdout.strip().splitlines()[:6]: print("   out:", l)
    for l in p.stderr.strip().splitlines()[-2:]: print("   err:", l)
    return p

def pacing():
    st = json.loads((HOME / "pacing.json").read_text()); now = time.time()
    return {"next (s from now)": {d: round(t - now) for d, t in st["next"].items()}, "backoff": st.get("backoff")}

def lift_hold():
    path = HOME / "pacing.json"
    st = json.loads(path.read_text()); st["next"]["::1"] = time.time(); st.pop("hist", None)
    path.write_text(json.dumps(st))
    print("   (test) hold on ::1 lifted; backoff kept:", st.get("backoff"))

srvs = [http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H), V6(("::1", WEB), H)]
for s in srvs: threading.Thread(target=s.serve_forever, daemon=True).start()
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                           "--no-default-browser-check", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(3)
    print("tree:", ROOT, subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
          "| abx/abx/cli.py sha1:", subprocess.run(["shasum", str(ROOT / "abx/abx/cli.py")], capture_output=True, text=True).stdout.split()[0][:12])
    B, X = f"http://[::1]:{WEB}", f"http://x.localhost:{WEB}"

    print("\n# S1. back to a 429 page Chrome kept in its HTTP cache (no cache header): nothing is sent")
    abx("open", B + "/busy")
    print("   pacing.json:", pacing())
    abx("open", X + "/list")
    lift_hold()
    n = len(HITS)
    abx("back")
    print("   server hits during back:", HITS[n:])
    print("   pacing.json:", pacing())

    print("\n# S2. back from a no-store 429 to the 200 page before it (no-store 200, so only the back/forward cache can restore it without a request)")
    lift_hold()
    abx("open", B + "/ok-ns")
    abx("open", B + "/busy-ns")
    print("   pacing.json:", pacing())
    lift_hold()
    n = len(HITS)
    abx("back")
    print("   server hits during back:", HITS[n:])
    print("   pacing.json:", pacing())

    print("\n# S3. a click on the 429 page's own Back button (history.back()) restores the 200 page: nothing is sent")
    lift_hold()
    abx("open", B + "/ok2-ns")
    abx("open", B + "/busy-ns-jsback")
    print("   pacing.json:", pacing())
    lift_hold()
    s = abx("snapshot")
    ref = next((tok for l in s.stdout.splitlines() if "Go back" in l for tok in l.replace("[", " ").replace("]", " ").split() if tok[:1] == "e" and tok[1:].isdigit()), None)
    print("   Go back ref:", ref)
    n = len(HITS)
    abx("click", ref or "e0")
    print("   server hits during click:", HITS[n:])
    print("   pacing.json:", pacing())

    print("\n# S4. a fresh empty-body 429 (Chrome's own error page, transferSize 0): must still hold ::1")
    lift_hold()
    n = len(HITS)
    abx("open", B + "/empty-ns")
    print("   server hits during open:", HITS[n:])
    print("   pacing.json:", pacing())
finally:
    chrome.terminate()
    try: chrome.wait(5)
    except Exception: chrome.kill()
    for s in srvs: s.shutdown()
