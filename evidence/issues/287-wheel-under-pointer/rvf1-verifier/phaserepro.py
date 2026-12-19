"""Verifier rvf1 #287 (copy of r1-review/tellrepro.py on busyphase.html): does the per-step box read pace wheel steps to the page's long tasks? Real abx CLI, throwaway
headless Chrome (fresh profile, port 9394), local page busyphase.html on 127.0.0.1:8844.
usage: python3 tellrepro.py <abx project dir> <label> <runs> <www dir> <scratch dir> <server.py>"""
import os, re, shutil, signal, subprocess, sys, time
ABX, LABEL, RUNS, WWW, S, SERVER = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]
PORT, HTTP = 9394, 8844
env = dict(os.environ, ABX_PORT=str(PORT), ABX_HOME=f"{S}/home-{LABEL}", ABX_PROFILE=f"{S}/prof-{LABEL}", ABX_PACE="0",
           ABX_AGENT="vf287")
def abx(*a):
    t = time.monotonic()
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=env, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr, round(time.monotonic() - t, 2)
def ref(snap, name):
    m = re.search(re.escape(f'button "{name}"') + r'.*?\[(e\d+)\]', snap)
    return m.group(1) if m else "e0"
for d in (f"{S}/prof-{LABEL}", f"{S}/home-{LABEL}"):
    shutil.rmtree(d, ignore_errors=True)
server = subprocess.Popen([sys.executable, SERVER, WWW, f"{S}/probe-{LABEL}.jsonl", str(HTTP)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={S}/prof-{LABEL}",
                           "--window-size=1200,800", "--no-first-run", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
try:
    for i in range(RUNS):
        o = abx("open", f"http://127.0.0.1:{HTTP}/busyphase.html?x={LABEL}{i}")
        s = abx("snapshot")
        a = abx("click", ref(s[1], "Near"))
        b = abx("click", ref(s[1], "Go"))
        st = next((ln for ln in abx("text")[1].splitlines() if ln.startswith("page=")), "")
        print(f"{LABEL} run {i}: exits={[o[0], s[0], a[0], b[0]]} far={b[1].splitlines()[0] if b[1] else ''!r} "
              f"far_s={b[2]} state: {st}", flush=True)
finally:
    chrome.send_signal(signal.SIGTERM)
    chrome.wait(timeout=10)
    server.terminate()
