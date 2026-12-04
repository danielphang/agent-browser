#!/usr/bin/env python3
"""#19 proof: two named profiles side by side on throwaway Chromes, the mismatch warning, and the refusals.

    uv run --project abx python stealth-check/t_profiles.py [--out DIR]

- Writes $ABX_HOME/profiles.json in a scratch dir: work -> (scratch/work, 9336), play -> (scratch/play, 9337),
  stale -> (scratch/stale, 9336: a wrong entry pointing at work's port).
- Serves stealth-check/www with server.py on 127.0.0.1:8781. Starts no Chrome itself: abx launches both.
- Never touches 9222/9333/9334/9335 or any real profile; kills the Chromes it caused (matched by scratch path) on exit.
- Prints `PASS|FAIL <check> — detail`; argv, exit code, stdout, stderr of every abx call go to transcript.txt.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / "stealth-check"
SCRATCH = Path(os.environ.get(
    "ABX_IT_BASE",
    "/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/abx-it"))
WEB = 8781
BASE = f"http://127.0.0.1:{WEB}"
PORTS = {"work": 9336, "play": 9337}
assert not set(PORTS.values()) & {9222, 9333, 9334, 9335}

ap = argparse.ArgumentParser()
ap.add_argument("--out")
args = ap.parse_args()

RUN = SCRATCH / time.strftime("profiles-%Y%m%d-%H%M%S")
HOME = RUN / "home"
HOME.mkdir(parents=True)
(HOME / "profiles.json").write_text(json.dumps({
    "work": {"dir": str(RUN / "work"), "port": PORTS["work"]},
    "play": {"dir": str(RUN / "play"), "port": PORTS["play"]},
    "stale": {"dir": str(RUN / "stale"), "port": PORTS["work"]},
}))
TRANSCRIPT = RUN / "transcript.txt"
BASE_ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
BASE_ENV.update(ABX_HOME=str(HOME), ABX_PACE="0")
RESULTS = []


def abx(*argv, **env):
    cmd = ["uv", "run", "--project", str(ROOT / "abx"), "abx", *argv]
    p = subprocess.run(cmd, capture_output=True, text=True, env={**BASE_ENV, **env}, timeout=90)
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ {' '.join(f'{k}={v}' for k, v in env.items())} abx {' '.join(argv)}\nexit={p.returncode}\n"
                f"--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n")
    return p


def check(name, ok, detail=""):
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name} — {detail}", flush=True)


def listener(port):
    out = subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"], capture_output=True, text=True).stdout
    return int(out.split()[0]) if out.split() else None


def cmdline(pid):
    return subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()


def run_checks():
    for port in PORTS.values():
        if listener(port):
            check(f"port {port} free before the run", False, f"pid {listener(port)} already listens")
            return
    w = abx("--profile", "work", "open", f"{BASE}/page2.html")
    check("work: `abx --profile work open` ok", w.returncode == 0, w.stdout.splitlines()[:2])
    p = abx("open", f"{BASE}/index.html", ABX_PROFILE_NAME="play")
    check("play: `ABX_PROFILE_NAME=play abx open` ok", p.returncode == 0, p.stdout.splitlines()[:2])

    pids = {n: listener(port) for n, port in PORTS.items()}
    check("both Chromes running side by side", all(pids.values()) and len(set(pids.values())) == 2, pids)
    for name, pid in pids.items():
        cl = cmdline(pid) if pid else ""
        want = f"--user-data-dir={RUN / name} --remote-debugging-port={PORTS[name]}"
        check(f"{name}: Chrome on {PORTS[name]} runs {RUN / name}", want in cl, cl)

    wt, pt = abx("--profile", "work", "text"), abx("--profile", "play", "text")
    check("work agent is in the work Chrome (page two)", "Page two button" in wt.stdout, wt.stdout.splitlines()[:3])
    check("play agent is in the play Chrome (probe page)", "Page two button" not in pt.stdout and pt.returncode == 0,
          pt.stdout.splitlines()[:3])
    states = {n: json.loads((HOME / "agents" / f"{n}.json").read_text()) for n in PORTS}
    check("separate agent state per profile", states["work"]["targetId"] != states["play"]["targetId"],
          {n: s["targetId"] for n, s in states.items()})
    for name in PORTS:
        s = abx("--profile", name, "snapshot")
        check(f"{name}: no mismatch warning", s.returncode == 0 and "warning:" not in s.stdout, s.stdout.splitlines()[:2])

    s = abx("--profile", "stale", "snapshot")
    lines = s.stdout.splitlines()
    check("stale entry on work's port: warning names both dirs", s.returncode == 0 and len(lines) > 1
          and lines[1].startswith("warning:") and str(RUN / "work") in lines[1] and str(RUN / "stale") in lines[1],
          lines[:2])
    check("stale: no Chrome launched for its dir", not (RUN / "stale").exists(), RUN / "stale")

    h = abx("snapshot", ABX_PORT=str(PORTS["work"]))
    check("ABX_PORT alone (a Chrome started by hand): no warning", h.returncode == 0 and "warning:" not in h.stdout,
          h.stdout.splitlines()[:2])
    for d in ("~/Library/Application Support/Google/Chrome", "~/library/application support/google/chrome"):
        r = abx("snapshot", ABX_PROFILE=d, ABX_PORT="9338")
        check(f"default Chrome data dir {d!r} refused, exit 2, nothing on 9338",
              r.returncode == 2 and "default Chrome data dir" in r.stdout and not listener(9338), r.stdout.strip())
    c = abx("--profile", "work", "snapshot", ABX_PORT=str(PORTS["play"]))
    check("ABX_PORT contradicting the profile refused, exit 2", c.returncode == 2 and "ABX_PORT" in c.stdout,
          c.stdout.strip())


def main():
    srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(SC / "www"), str(RUN / "probe.jsonl"), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        run_checks()
    finally:
        for sig in ("-TERM", "-9"):
            subprocess.run(["pkill", sig, "-f", f"user-data-dir={RUN}"], capture_output=True)
            time.sleep(1)
        srv.terminate()
        if args.out:
            Path(args.out).mkdir(parents=True, exist_ok=True)
            for f in ("transcript.txt", "probe.jsonl", "home/profiles.json"):
                if (RUN / f).exists():
                    shutil.copy(RUN / f, Path(args.out) / Path(f).name)
    print(f"{sum(RESULTS)}/{len(RESULTS)} passed; run dir {RUN}")
    return 0 if RESULTS and all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
