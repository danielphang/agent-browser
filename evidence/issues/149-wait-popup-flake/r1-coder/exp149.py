"""#149 experiment. Runs the #34 sequence (open, snapshot, click, wait --text, snapshot) `runs` times on one throwaway
Chrome against exp149.html, an instrumented copy of waitpopup.html that POSTs what the page saw: its visibility, how
late each timer fired (el, ms after the click), navigator.userActivation.isActive, and whether window.open returned a
window. With `allow`, the profile's Preferences also allow popups on the probe origin (the #149 fix) before launch.

    ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=<dir> \
      uv run --project <root>/abx python exp149.py <root> <popup ms> <text ms> <runs> [allow] [probes]

Prints one line per run: abx timings and outputs, then each page reading; the popup tab is closed after each run (test
cleanup) so the next run continues in the opener. The exp-*.txt runs used it from r1-coder/exp/, moved here before
the first evidence commit (slim.py moves round subfolders out of git)."""
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

root, popup, text, runs = Path(sys.argv[1]).resolve(), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
allow, probes = "allow" in sys.argv[5:], "probes" in sys.argv[5:]
sys.argv = ["t_abx.py"]
spec = importlib.util.spec_from_file_location("t_abx", root / "stealth-check" / "t_abx.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
assert not t.port_open(t.CDP_PORT) and not t.port_open(t.WEB_PORT), "port in use"
if allow:
    prefs = t.PROFILE / "Default" / "Preferences"
    p = json.loads(prefs.read_text())
    p["profile"] = {"content_settings": {"exceptions": {"popups": {f"{t.BASE},*": {"setting": 1}}}}}
    prefs.write_text(json.dumps(p))
www = t.RUN / "www"
shutil.copytree(t.SC / "www", www)
shutil.copy(Path(__file__).with_name("exp149.html"), www / "exp149.html")
srv = subprocess.Popen([sys.executable, str(t.SC / "server.py"), str(www), str(t.LOG), str(t.WEB_PORT), str(t.HDRLOG)])


def tabs():
    return json.loads(t.DIRECT.open(f"http://127.0.0.1:{t.CDP_PORT}/json/list", timeout=5).read())


try:
    for _ in range(50):
        try:
            t.DIRECT.open(t.BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    print("allow popups:", allow, "| front:", t.chrome.frontmost(), flush=True)
    r = t.abx("open", t.BASE + "/index.html?tag=it")
    print("launch open:", r.code, r.line1, flush=True)
    passed = 0
    for i in range(runs):
        q = f"run={i}&popup={popup}&text={text}" + ("&probes=1" if probes else "")
        o = t.abx("open", f"{t.BASE}/exp149.html?{q}")
        s = t.abx("snapshot")
        c = t.abx("click", t.ref(s.out, "button", "Open during wait") or "e0")
        w = t.abx("wait", "--text", "Opener done", "--timeout", "20")
        n = t.abx("snapshot")
        want = f"new tab: {t.BASE}/waitpopup.html?popup=1"
        ok = (o.code == 0 and c.code == 0 and "new tab:" not in c.out and w.code == 0 and "new tab:" not in w.out
              and n.code == 0 and want in n.out)
        passed += ok
        got = [g for ln in t.LOG.read_text().splitlines() if ln.startswith('{"exp":149')
               and (g := json.loads(ln)).get("run") == str(i)]
        print(f"run {i}: {'PASS' if ok else 'FAIL'} click {c.code} {c.secs:.1f}s new tab={'new tab:' in c.out}; "
              f"wait {w.code} {w.secs:.1f}s new tab={'new tab:' in w.out}; next snapshot new tab={want in n.out}; "
              f"load={subprocess.run(['sysctl', '-n', 'vm.loadavg'], capture_output=True, text=True).stdout.strip()}",
              flush=True)
        for g in got:
            print("   ", {k: v for k, v in g.items() if k not in ("exp", "run")}, flush=True)
        for tb in tabs():
            if tb.get("type") == "page" and "popup=1" in tb.get("url", ""):  # test cleanup only
                t.DIRECT.open(f"http://127.0.0.1:{t.CDP_PORT}/json/close/{tb['id']}", timeout=5).read()
        time.sleep(1)
    print(f"RESULT: {passed}/{runs} passed (popup {popup} ms, text {text} ms, allow popups {allow})")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    print(f"run dir: {t.RUN}")
