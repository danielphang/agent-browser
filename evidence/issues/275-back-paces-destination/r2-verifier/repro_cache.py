"""#275 rf1 coder: reproduce V1-check177-cache. Check 177's steps, one abx tree (argv[1]) and one 429 shape (argv[2]).

argv[2] is `cacheable` (t_abx.py's Busy handler at 5ffa5052: 429, Retry-After 120, text/html, no cache header) or
`no-store` (the same plus Cache-Control: no-store). The real abx CLI against a throwaway headless Chrome on 9345 with
a temp profile, pacing on. Steps as in check 177: open [::1]/first (429, hold), open a 127.0.0.1 page, then
ABX_MAX_WAIT=5 back. Prints each command and the 429 server's document hits.
"""
import http.server, json, os, pathlib, socket, subprocess, sys, tempfile, threading, time

ROOT, SHAPE = pathlib.Path(sys.argv[1]).resolve(), sys.argv[2]
PORT, WEB = 9345, 8795
RUN = pathlib.Path(tempfile.mkdtemp(prefix="rf1-275-"))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_HOME": str(RUN / "home"), "ABX_AGENT": "rf1-275"}
HITS = []


class Busy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/favicon.ico":
            HITS.append((time.time(), self.path))
        self.send_response(429)
        self.send_header("Retry-After", "120")
        if SHAPE == "no-store":
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<title>Too Many Requests</title><p>slow down</p>")

    def log_message(self, *a):
        pass


class Free(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b"<title>probe</title><p>free</p>")

    def log_message(self, *a):
        pass


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


def abx(*a, **env):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "--frozen", "abx", *a], env=ENV | env,
                       capture_output=True, text=True, timeout=300, cwd=ROOT)
    print(f"$ {' '.join(f'{k}={v}' for k, v in env.items())} abx {' '.join(a)}   [exit {p.returncode}]")
    for l in p.stdout.strip().splitlines(): print("   out:", l)
    for l in p.stderr.strip().splitlines():
        if not l.lstrip().startswith(("Using CPython", "Creating virtual", "Building", "Built", "Installed")):
            print("   err:", l)
    return p


srvs = [V6(("::1", WEB), Busy), http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Free)]
for s in srvs: threading.Thread(target=s.serve_forever, daemon=True).start()
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                           "--no-default-browser-check", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(3)
    print(f"tree: {ROOT}  429 shape: {SHAPE}")
    abx("open", f"http://[::1]:{WEB}/first")
    abx("open", f"http://127.0.0.1:{WEB}/index.html?tag=back429")
    b = abx("back", ABX_MAX_WAIT="5")
    hits = [h for _, h in HITS]
    print("server hits:", hits)
    print("check 177 clauses: back exit 1 =", b.returncode == 1, "| hits == ['/first'] =", hits == ["/first"])
finally:
    chrome.terminate()
    chrome.wait()
    for s in srvs: s.shutdown()
