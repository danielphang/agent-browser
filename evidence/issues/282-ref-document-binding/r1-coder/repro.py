"""#282 reproduction: the page case, the replaceState case, the back case and the iframe case, with a throwaway
Chrome (port 9437, own profile) driving the abx at <abx project dir> against stealth-check/www on 127.0.0.1:8851.
usage: python repro.py <abx project dir> <www dir> <out transcript>"""
import os, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ABX, WWW, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
PORT, CDP = 8851, 9437
base = Path(tempfile.mkdtemp(prefix="i282-"))
env = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(base / "profile"), ABX_HOME=str(base / "home"), ABX_PACE="0",
           ABX_AGENT="repro")
srv = subprocess.Popen([sys.executable, str(Path(WWW).parent / "server.py"), WWW, str(base / "probe.jsonl"), str(PORT)])
log = []


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=env, capture_output=True, text=True, timeout=120)
    log.append(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}")
    return p


def ref(out, role, name):
    import re
    for line in out.splitlines():
        m = re.match(r'\s*- (\S+) "(.*?)".*\[((?:f\d+)?e\d+)\]', line)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    return "e0"


try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/rows.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    rows = f"http://a.localhost:{PORT}/rows.html"
    log.append("## page case: list, link to the other site, open of the same list URL, then an old ref")
    abx("open", rows)
    s = abx("snapshot").stdout
    details, cancel = ref(s, "link", "8:10 AM details"), ref(s, "button", "Cancel 9:20 AM")
    abx("click", details)
    abx("open", rows)
    abx("click", cancel)
    abx("text")
    log.append("## replaceState case: snapshot, a click that only calls history.replaceState, then a ref from that snapshot")
    s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Show 9:20 AM only"))
    abx("click", ref(s, "button", "Cancel 9:20 AM"))
    abx("text")
    log.append("## back case: snapshot, a link to the other site, back (the same document, if restored from the "
               "back/forward cache), then a ref from that snapshot")
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "8:10 AM details"))
    abx("back")
    abx("click", ref(s, "button", "Cancel 10:30 AM"))
    abx("text")
    log.append("## iframe case: the booking frame navigates cross-site, then an old frame ref")
    abx("open", f"http://127.0.0.1:{PORT}/booking.html")
    time.sleep(1)
    s = abx("snapshot").stdout
    abx("click", ref(s, "link", "Continue to payment"))
    abx("wait", "--text", "Step 2: payment")
    abx("click", ref(s, "button", "Help"))
    abx("text")
finally:
    OUT.write_text("\n".join(log))
    subprocess.run(["pkill", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    shutil.rmtree(base, ignore_errors=True)
