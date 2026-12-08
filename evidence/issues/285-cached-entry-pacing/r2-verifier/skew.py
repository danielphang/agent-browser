"""#285 r2 verifier, V285-1 on the real thing: a fresh 429 fetched into a renderer whose clock lags.
The real abx CLI of the tree in argv[1] against a throwaway headless Chrome (port 9352, temp profile) and local servers
on 127.0.0.1/[::1]:8862, pacing on. The tree's DOC_JS is patched to read performance.timeOrigin one hour early on any
page whose path holds "skew" (the lag a machine sleep between two renderer starts would give), nothing else changed.
  K1 from an x.localhost page, a click on a link to [::1]/busy-skew-ns: a fresh no-store 429 the server answers, in
     another site's renderer, reading older than the page the click left. The site did answer 429: ::1 must be held
     and its streak doubled."""
import http.server, json, os, pathlib, socket, subprocess, sys, tempfile, threading, time

ROOT = pathlib.Path(sys.argv[1])
PORT, WEB = 9352, 8862
RUN = pathlib.Path(tempfile.mkdtemp(prefix="v285r2-skew-"))
HOME = RUN / "home"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_HOME": str(HOME), "ABX_AGENT": "v285r2"}
HITS = []
B, X = f"http://[::1]:{WEB}", f"http://x.localhost:{WEB}"


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.path)
        busy = self.path.startswith("/busy")
        self.send_response(429 if busy else 200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        body = (b"<title>busy</title><p>slow down</p>" if busy else
                f"<title>list</title><a href='{B}/busy-skew-ns'>Next page</a>".encode())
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


def pacing():
    st = json.loads((HOME / "pacing.json").read_text()); now = time.time()
    return {"next (s from now)": {d: round(t - now) for d, t in st["next"].items()}, "backoff": st.get("backoff")}


def lift_hold():
    path = HOME / "pacing.json"
    st = json.loads(path.read_text()); st["next"] = {d: time.time() for d in st["next"]}; st.pop("hist", None)
    path.write_text(json.dumps(st))
    print("   (test) holds lifted; backoff kept:", st.get("backoff"))


srvs = [http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H), V6(("::1", WEB), H)]
for s in srvs:
    threading.Thread(target=s.serve_forever, daemon=True).start()
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                           "--no-default-browser-check", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(3)
    cli = (ROOT / "abx/abx/cli.py").read_text()
    print("tree:", ROOT, "| DOC_JS:", next(l for l in cli.splitlines() if l.startswith("DOC_JS")))
    print("   age rule present:", "AGE_JS" in cli, "| order rule present:", "doc < doc_before" in cli or "doc > doc_before" in cli)
    print("\n# K0. a first 429 from ::1: held, streak 1")
    abx("open", B + "/busy-ns")
    print("   pacing.json:", pacing())
    lift_hold()
    print("\n# K1. from an x.localhost page, click a link to a fresh no-store 429 on ::1 whose timeOrigin reads 1 h early")
    abx("open", X + "/list-ns")
    s = abx("snapshot")
    ref = next((tok for l in s.stdout.splitlines() if "Next page" in l
                for tok in l.replace("[", " ").replace("]", " ").split() if tok[:1] == "e" and tok[1:].isdigit()), None)
    print("   link ref:", ref)
    lift_hold()
    n = len(HITS)
    c = abx("click", ref or "e0")
    print("   server hits during click:", HITS[n:])
    st = pacing()
    print("   pacing.json:", st)
    held = st["next (s from now)"].get("::1", 0) > 60
    print(f"   VERDICT K1: backoff line={'backoff: HTTP 429 from ::1' in c.stdout} streak={st['backoff'].get('::1')} "
          f"::1 held={held} -> {'site held (correct)' if held and st['backoff'].get('::1') == 2 else 'NO HOLD after a real 429 (D12 tell)'}")
finally:
    chrome.terminate()
    try:
        chrome.wait(5)
    except Exception:
        chrome.kill()
    for s in srvs:
        s.shutdown()
