"""Verifier #282 reproduction: the issue's cases plus paths the tests miss, run against one abx tree with a throwaway
Chrome (own profile, port CDP) on local pages only (the branch's stealth-check/www plus the verifier's pages, served
on 127.0.0.1 under *.localhost names). cspsbx.html is served with `Content-Security-Policy: sandbox`.
usage: python vrepro.py <abx project dir> <www dir> <extra pages dir> <out transcript>"""
import http.server, os, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

ABX, WWW, EXTRA, OUT = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
PORT, CDP = 8861, 9447
base = Path(tempfile.mkdtemp(prefix="v282-"))
root = base / "www"
shutil.copytree(WWW, root)
for p in Path(EXTRA).glob("*.html"):
    shutil.copy(p, root / p.name)


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k):
        super().__init__(*a, directory=str(root), **k)

    def end_headers(s):
        if s.path.startswith("/cspsbx.html"):
            s.send_header("Content-Security-Policy", "sandbox")
        s.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(s):
        s.rfile.read(int(s.headers.get("content-length", 0)))
        s.send_response(204)
        s.end_headers()

    def log_message(s, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
env = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(base / "profile"), ABX_HOME=str(base / "home"), ABX_PACE="0",
           ABX_AGENT="vrepro")
log = []


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=env, capture_output=True, text=True, timeout=120)
    log.append(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}")
    return p


def ref(out, role, name):
    for line in out.splitlines():
        m = re.match(r'\s*- (\S+) "(.*?)".*\[((?:f\d+)?e\d+)\]', line)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    log.append(f"# (verifier) no ref for {role} {name!r} in that snapshot")
    return "e0"


def case(title):
    log.append(f"## {title}")


H_ = f"http://127.0.0.1:{PORT}"
try:
    rows = f"http://a.localhost:{PORT}/rows.html"
    case("A page case (issue): list, link to the other site, open of the same list URL, then an old ref")
    abx("open", rows)
    s = abx("snapshot").stdout
    details, cancel = ref(s, "link", "8:10 AM details"), ref(s, "button", "Cancel 9:20 AM")
    abx("click", details)
    abx("open", rows)
    abx("click", cancel)
    abx("text")

    case("B replaceState: snapshot, a click that only calls history.replaceState, then an old ref")
    s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Show 9:20 AM only"))
    abx("click", ref(s, "button", "Cancel 9:20 AM"))
    abx("text")

    case("C fragment: snapshot, open of the same URL plus #later (same-document), then an old ref")
    s = abx("snapshot").stdout
    abx("open", rows + "?only=920#later")
    abx("click", ref(s, "button", "Cancel 10:30 AM"))
    abx("text")

    case("D frame case (issue): the booking frame goes cross-site to step 2, then an old frame ref")
    abx("open", f"{H_}/booking.html")
    abx("wait", "--text", "Step 1")
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "Continue to payment"))
    abx("wait", "--text", "Step 2: payment")
    abx("click", ref(s, "button", "Help"))
    abx("text")

    case("E cross-site iframe with sandbox (no allow-scripts): a ref in it, fresh snapshot, nothing navigated")
    abx("open", f"{H_}/sbx-top.html")
    abx("wait", "--text", "Static widget")
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "Next step"))
    abx("wait", "--text", "Widget done", "--timeout", "5")
    abx("text")

    case("E2 same-site iframe with sandbox (no allow-scripts): a ref in it, fresh snapshot")
    abx("open", f"{H_}/sbx-top.html?same=1")
    abx("wait", "--text", "Static widget")
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "Next step"))
    abx("wait", "--text", "Widget done", "--timeout", "5")
    abx("text")

    case("F page served with CSP sandbox (scripts disabled): a ref, fresh snapshot")
    abx("open", f"{H_}/cspsbx.html")
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "Next page"))

    case("G in-process frame goes to its step 2 (same site), then an old frame ref")
    abx("open", f"{H_}/ip-top.html")
    abx("wait", "--text", "Frame step 1")
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "Go to step 2"))
    abx("wait", "--text", "Frame step 2")
    abx("click", ref(s, "button", "Help 1"))
    abx("text")

    case("H out-of-process frame goes back to the page's own site (now in process), then an old frame ref")
    abx("open", f"{H_}/ip-top.html?cross=1")
    abx("wait", "--text", "Frame step 1")
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "Go to step 2"))
    abx("wait", "--text", "Frame step 2")
    abx("click", ref(s, "button", "Help 1"))
    abx("text")
finally:
    OUT.write_text("\n".join(log) + "\n")
    subprocess.run(["pkill", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    shutil.rmtree(base, ignore_errors=True)
