"""#285 r1 verifier: paths the tests do not cover, with the real abx CLI of the tree in argv[1] against a throwaway
headless Chrome (port 9350, temp profile; argv[2] == "nobfc" launches it with the back/forward cache disabled) and
local servers on 127.0.0.1/[::1]:8852. Pacing on; the ::1 hold is lifted by hand before each paced act, streak kept.
  P1 `back` to a 200 page Chrome takes from its HTTP cache (no back/forward cache): nothing sent, streak must stay.
  P2 `open` of a max-age 200 page Chrome already holds: nothing sent, streak must stay.
  P3 `open` of a no-store 200 page: fetched, so the streak must end (guard: a real 200 still counts).
  P4 a page script's history.forward() restoring a newer page: the documented blind spot (counts as on main)."""
import http.server, json, os, pathlib, socket, subprocess, sys, tempfile, threading, time

ROOT, MODE = pathlib.Path(sys.argv[1]), (sys.argv[2] if len(sys.argv) > 2 else "")
PORT, WEB = 9350, 8852
RUN = pathlib.Path(tempfile.mkdtemp(prefix="v285-extra-"))
HOME = RUN / "home"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_HOME": str(HOME), "ABX_AGENT": "v285"}
HITS = []


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.path)
        p = self.path
        busy = p.startswith("/busy")
        self.send_response(429 if busy else 200)
        self.send_header("Content-Type", "text/html")
        if "-ns" in p:
            self.send_header("Cache-Control", "no-store")
        elif "-max" in p:
            self.send_header("Cache-Control", "max-age=600")
        self.end_headers()
        body = b"<title>busy</title><p>slow down</p>" if busy else b"<title>page</title><p>page</p>"
        if "fwd" in p:
            body += b"<button onclick='history.forward()'>Go forward</button>"
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


def abx(*a):
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a],
                       env=ENV, capture_output=True, text=True, timeout=300, cwd=ROOT)
    print(f"$ abx {' '.join(a)}   [exit {p.returncode}, {time.time() - t:.1f}s]")
    for l in p.stdout.strip().splitlines()[:6]:
        print("   out:", l)
    for l in p.stderr.strip().splitlines()[-2:]:
        print("   err:", l)
    return p


def backoff():
    return json.loads((HOME / "pacing.json").read_text()).get("backoff")


def lift():
    path = HOME / "pacing.json"
    st = json.loads(path.read_text()); st["next"]["::1"] = time.time(); st.pop("hist", None)
    path.write_text(json.dumps(st))


def step(label, *a):
    lift(); n = len(HITS)
    p = abx(*a)
    print(f"   [{label}] server hits: {HITS[n:]}  backoff after: {backoff()}")
    return p


srvs = [http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H), V6(("::1", WEB), H)]
for s in srvs:
    threading.Thread(target=s.serve_forever, daemon=True).start()
flags = ["--disable-features=BackForwardCache"] if MODE == "nobfc" else []
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                           "--no-default-browser-check", *flags, "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(3)
    print("tree:", ROOT, "| cli.py sha1:",
          subprocess.run(["shasum", str(ROOT / "abx/abx/cli.py")], capture_output=True, text=True).stdout.split()[0][:12],
          "| chrome flags:", flags)
    B = f"http://[::1]:{WEB}"
    if MODE == "nobfc":
        print("\n# P1 back to a cacheable 200 page with the back/forward cache off (HTTP cache, transferSize 0)")
        abx("open", B + "/list")
        abx("open", B + "/busy-ns")
        step("P1 back", "back")
    else:
        print("\n# P2 open of a max-age 200 page Chrome already holds")
        abx("open", B + "/page-max")
        abx("open", B + "/busy-ns")
        step("P2 open cached", "open", B + "/page-max")
        print("\n# P3 open of a no-store 200 page (fetched): the streak must end")
        abx("open", B + "/busy-ns")
        step("P3 open fetched", "open", B + "/page-ns")
        print("\n# P4 page script history.forward() restoring a newer 200 page (out of scope, as on main)")
        abx("open", B + "/start-fwd")
        abx("open", B + "/later")
        abx("back")
        abx("open", B + "/busy-ns")  # replaces forward history; so build the forward case without a 429 between
        lift()
        abx("open", B + "/a-fwd")
        abx("open", B + "/b")
        lift(); abx("back")
        st = json.loads((HOME / "pacing.json").read_text()); st["backoff"] = {"::1": 1}
        (HOME / "pacing.json").write_text(json.dumps(st))
        print("   (test) streak set to {'::1': 1} before the forward click")
        s = abx("snapshot")
        ref = next((tok for l in s.stdout.splitlines() if "Go forward" in l
                    for tok in l.replace("[", " ").replace("]", " ").split() if tok[:1] == "e" and tok[1:].isdigit()), "e0")
        step("P4 history.forward()", "click", ref)
finally:
    chrome.terminate()
    try:
        chrome.wait(5)
    except Exception:
        chrome.kill()
    for s in srvs:
        s.shutdown()
