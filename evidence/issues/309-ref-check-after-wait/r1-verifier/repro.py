"""#309 verifier reproduction, a page case and a frame case, in a throwaway Chrome (CDP 9347, its own profile) driven by
the abx at <abx project dir>, against stealth-check/www served on 127.0.0.1:8794.

page:  `open` rows.html on a.localhost, `snapshot`, hold a.localhost's next act for 8 s in pacing.json, `click` the
       snapshot's "Cancel 9:20 AM". During the wait a CDP client of its own (not abx) loads rows.html on b.localhost,
       then on a.localhost again: a new renderer process with one more row at the top. Readback: `abx text`.
frame: `open` frames.html on a.localhost (its cross-site iframe is frame.html on localhost, out of process),
       `snapshot`, hold a.localhost for 8 s, `type` "hello" into the snapshot's "cross frame field" (a frame ref; `type`
       attaches the frame before the wait). During the wait the CDP client sets that iframe's src to frame.html on
       b.localhost (?name=moved): another site, so a new process, with the same layout. Readback: `abx text`, which
       reads frame text, shows "<name> typed <value>" for the frame whose field got input.
The last run of each case is a control: the same wait, nothing loads.
usage: uv run --project <abx project dir> python repro.py <abx project dir> <www dir> <out transcript> <page|frame> [runs]"""
import fcntl, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

from websockets.sync.client import connect

ABX, WWW, OUT, CASE = sys.argv[1], sys.argv[2], Path(sys.argv[3]), sys.argv[4]
RUNS = int(sys.argv[5]) if len(sys.argv) > 5 else 3
PORT, CDP = 8794, 9347
base = Path(tempfile.mkdtemp(prefix="v309-"))
env = {k: v for k, v in os.environ.items() if k not in ("ABX_PACE", "ABX_PROFILE_NAME", "ABX_MAX_WAIT", "ABX_AGENT")}
env.update(ABX_PORT=str(CDP), ABX_PROFILE=str(base / "profile"), ABX_HOME=str(base / "home"))
A = f"http://a.localhost:{PORT}/" + ("rows.html" if CASE == "page" else "frames.html")
TARGET = ("button", "Cancel 9:20 AM") if CASE == "page" else ("textbox", "cross frame field")
srv = subprocess.Popen([sys.executable, str(Path(WWW).parent / "server.py"), WWW, str(base / "probe.jsonl"), str(PORT)])
log = [f"# case {CASE}; abx project {ABX}; pages {WWW}; {time.ctime()}"]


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


def load(target_id):
    """The load during the wait, from a CDP client that is not abx; returns what the page then shows."""
    ws_url = json.load(urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/version"))["webSocketDebuggerUrl"]
    with connect(ws_url, max_size=None) as ws:
        ids = iter(range(1, 100))

        def send(method, params=None, sid=None):
            msg = {"id": next(ids), "method": method, "params": params or {}, **({"sessionId": sid} if sid else {})}
            ws.send(json.dumps(msg))
            while (r := json.loads(ws.recv())).get("id") != msg["id"]:
                pass
            return r.get("result", r)

        def ev(expr):
            return send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, sid)["result"].get("value")

        sid = send("Target.attachToTarget", {"targetId": target_id, "flatten": True})["sessionId"]
        if CASE == "page":
            for url in (f"http://b.localhost:{PORT}/rows.html", A):
                send("Page.navigate", {"url": url}, sid)
                time.sleep(1.0)
            return ev("location.href + ' rows=' + document.querySelectorAll('li').length")
        ev(f"document.getElementById('cross').src = 'http://b.localhost:{PORT}/frame.html?name=moved'")
        time.sleep(1.5)
        frames = [t["url"] for t in send("Target.getTargets")["targetInfos"] if t["type"] == "iframe"]
        src = ev("document.getElementById('cross').src")
        return f"cross iframe src={src}; iframe targets={frames}"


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
        time.sleep(1.0)  # the cross-site iframe's document arrives
        target = ref(abx(agent, "snapshot").stdout, *TARGET)
        tid = json.loads((base / "home" / "agents" / f"{agent}.json").read_text())["targetId"]
        hold("a.localhost", 8)
        t0 = time.time()
        argv = ["click", target] if CASE == "page" else ["type", target, "hello"]
        p = subprocess.Popen(["uv", "run", "--project", ABX, "abx", *argv], env=dict(env, ABX_AGENT=agent),
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        waited = ""
        while "paced:" not in waited and p.poll() is None:
            waited = p.stderr.readline()
        if not control:
            shown = load(tid)
            log.append(f"# during the wait ({time.time() - t0:.1f}s after the act started): {shown}")
        out, err = p.communicate(timeout=120)
        log.append(f"$ ABX_AGENT={agent} abx {' '.join(argv)}   (the snapshot's {TARGET[1]})\n[exit {p.returncode}]\n"
                   f"{out}{waited}{err}")
        abx(agent, "text")
finally:
    OUT.write_text("\n".join(log) + "\n")
    subprocess.run(["pkill", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    shutil.rmtree(base, ignore_errors=True)
