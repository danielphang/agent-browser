"""#289 spike 4: does an alert that latealert.html shows on its own (4 s after loading, after the abx act ended) stay up
in the agent's window, as on a dialog-held tab, or does Chrome close it at once? The integration check ALL_CHECKS[213]
found the page still answering 5.5 s after loading. Real abx CLI of this worktree; it launches a headed Chrome on
port 9556 (open -na, as for the user) with a scratch profile; local server on 127.0.0.1:8899. Two layouts: the alerting
agent's window opened last (it alone), or opened before another agent's window. The tab's title says whether the alert
returned ('Alert answered') or is still up ('Late alert').
argv[1] == "wait": instead, the alert comes while `abx wait` (no act, so Page is not enabled) holds a session on the
tab; then `abx open` runs with the alert up, if it stayed up.""" 
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[5]
PORT, WEB = 9556, 8899
BASE = f"http://127.0.0.1:{WEB}"
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i289-late-"))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"), "ABX_PACE": "0"}


def abx(agent, *a):
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV | {"ABX_AGENT": agent},
                       capture_output=True, text=True, timeout=120)
    print(f"[{agent}] $ abx {' '.join(a)}   [exit {p.returncode}, {time.time() - t:.1f}s] "
          f"{' | '.join(p.stdout.strip().splitlines()[:3])}", flush=True)
    return p


def target(agent):
    tid = json.loads((RUN / "home" / "agents" / f"{agent}.json").read_text())["targetId"]
    return next((t for t in json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
                 if t["id"] == tid), {})


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                        str(RUN / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    print("front app:", subprocess.run(["lsappinfo", "info", "-only", "bundleid", subprocess.run(
        ["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()], capture_output=True, text=True).stdout.strip())
    if sys.argv[1:] == ["wait"]:
        abx("w", "open", BASE + "/latealert.html")
        abx("w", "wait", "--text", "never on this page", "--timeout", "8")
        print(f"  after the wait: title={target('w').get('title')!r}", flush=True)
        time.sleep(2)
        print(f"  2 s later: title={target('w').get('title')!r}", flush=True)
        abx("w", "open", BASE + "/page2.html?tag=after-wait")
        t = target("w")
        print(f"  after: url={t.get('url')} title={t.get('title')!r}")
        sys.exit(0)
    for layout, agents in (("alerting window opened last", ["solo"]), ("another agent's window opened after it",
                                                                        ["first", "later"])):
        print(f"=== {layout}")
        alerting = agents[0]
        abx(alerting, "open", BASE + "/latealert.html")
        for other in agents[1:]:
            abx(other, "open", BASE + "/page2.html?tag=other")
        for s in (2, 4, 6):
            time.sleep(2)
            t = target(alerting)
            print(f"  {s + (1 if len(agents) > 1 else 0)}+ s after the open: title={t.get('title')!r}", flush=True)
        abx(alerting, "open", BASE + f"/page2.html?tag=after-{alerting}")
        print(f"  after: {target(alerting).get('url')}")
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
