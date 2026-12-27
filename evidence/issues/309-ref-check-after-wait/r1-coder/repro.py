"""#309 reproduction, page case. A throwaway Chrome (CDP 9346, own profile) driven by the abx at <abx project dir>,
against stealth-check/www served on 127.0.0.1:8793. Each run: a new agent tab opens the list on a.localhost and takes a
snapshot; pacing.json then holds a.localhost's next act for 8 s, and `abx click` on the snapshot's "Cancel 9:20 AM"
waits its turn. During that wait a CDP client of its own (not abx) loads the list on b.localhost, then the list on
a.localhost again: a new renderer process, with one more row at the top (rows.html). A last control run waits the same
way with no load in between. The transcript shows each click's output and the row the page saw clicked (`abx text`).
usage: uv run --project <abx project dir> python repro.py <abx project dir> <www dir> <out transcript> [runs]"""
import fcntl, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

from websockets.sync.client import connect

ABX, WWW, OUT = sys.argv[1], sys.argv[2], Path(sys.argv[3])
RUNS = int(sys.argv[4]) if len(sys.argv) > 4 else 3
PORT, CDP = 8793, 9346
base = Path(tempfile.mkdtemp(prefix="i309-"))
env = {k: v for k, v in os.environ.items() if k not in ("ABX_PACE", "ABX_PROFILE_NAME", "ABX_MAX_WAIT", "ABX_AGENT")}
env.update(ABX_PORT=str(CDP), ABX_PROFILE=str(base / "profile"), ABX_HOME=str(base / "home"))
A, B = f"http://a.localhost:{PORT}/rows.html", f"http://b.localhost:{PORT}/rows.html"
srv = subprocess.Popen([sys.executable, str(Path(WWW).parent / "server.py"), WWW, str(base / "probe.jsonl"), str(PORT)])
log = []


def abx(agent, *a):
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=dict(env, ABX_AGENT=agent), capture_output=True,
                       text=True, timeout=120)
    log.append(f"$ ABX_AGENT={agent} abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}")
    return p


def ref(out, role, name):
    for line in out.splitlines():
        m = re.match(r'\s*- (\S+) "(.*?)".*\[((?:f\d+)?e\d+)\]', line)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    return "e0"


def hold(domain, seconds):
    """Set the domain's next act slot in pacing.json, under the lock abx's Pacer takes."""
    path = base / "home" / "pacing.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        st = json.loads(f.read() or "{}")
        st.setdefault("next", {})[domain] = time.time() + seconds
        f.seek(0)
        f.truncate()
        json.dump(st, f)


def hop(target_id):
    """Load B, then A, in the agent's tab, as a page's redirect out and back would; returns what A then shows."""
    ws_url = json.load(urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/version"))["webSocketDebuggerUrl"]
    with connect(ws_url, max_size=None) as ws:
        ids = iter(range(1, 100))

        def send(method, params=None, sid=None):
            msg = {"id": next(ids), "method": method, "params": params or {}, **({"sessionId": sid} if sid else {})}
            ws.send(json.dumps(msg))
            while (r := json.loads(ws.recv())).get("id") != msg["id"]:
                pass
            return r.get("result", r)

        sid = send("Target.attachToTarget", {"targetId": target_id, "flatten": True})["sessionId"]
        for url in (B, A):
            send("Page.navigate", {"url": url}, sid)
            time.sleep(1.0)
        shown = send("Runtime.evaluate", {"expression": "location.href + ' rows=' + document.querySelectorAll('li').length",
                                          "returnByValue": True}, sid)
        return shown["result"]["value"]


try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/rows.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    for i in range(1, RUNS + 2):
        agent, control = f"run{i}", i > RUNS
        log.append(f"## run {i}" + (" (control: nothing loads during the wait)" if control else ""))
        hold("a.localhost", 0)
        abx(agent, "open", A)
        cancel = ref(abx(agent, "snapshot").stdout, "button", "Cancel 9:20 AM")
        tid = json.loads((base / "home" / "agents" / f"{agent}.json").read_text())["targetId"]
        hold("a.localhost", 8)
        t0 = time.time()
        p = subprocess.Popen(["uv", "run", "--project", ABX, "abx", "click", cancel], env=dict(env, ABX_AGENT=agent),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        waited = ""
        while "paced:" not in waited and p.poll() is None:
            waited = p.stderr.readline()
        if not control:
            shown = hop(tid)
            log.append(f"# during the wait ({time.time() - t0:.1f}s after the click started): the tab shows {shown}")
        out, err = p.communicate(timeout=120)
        log.append(f"$ ABX_AGENT={agent} abx click {cancel}   (the snapshot's Cancel 9:20 AM)\n[exit {p.returncode}]\n"
                   f"{out}{waited}{err}")
        abx(agent, "text")
finally:
    OUT.write_text("\n".join(log) + "\n")
    subprocess.run(["pkill", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    shutil.rmtree(base, ignore_errors=True)
