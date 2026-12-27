#!/usr/bin/env python3
"""#460 proof, main against the branch, on one throwaway Chrome (CDP 9340, profile <scratch>/other).

    python3 port_alone.py <scratch dir> <main abx binary> <branch abx binary>

The branch's abx launches the Chrome with ABX_PROFILE=<scratch>/other. Each case then runs on main and on the
branch with ABX_HOME=<scratch>/home-<build>, whose profiles.json maps `x` to that Chrome's dir and port. Every run
has HOME=<scratch>/fakehome, so the default ~/.agent-chrome is <scratch>/fakehome/.agent-chrome and no run can
reach the real agent profile; a run starts only while 9340 has a listener, so no run launches a Chrome.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

S, MAIN, BRANCH = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
PORT = 9340
OTHER = S / "other"
BASE = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {"ABX_PACE": "0"}
CASES = [
    ("port alone", ["snapshot"], {"ABX_PORT": str(PORT)}),
    ("port and matching profile", ["snapshot"], {"ABX_PORT": str(PORT), "ABX_PROFILE": str(OTHER)}),
    ("--profile x", ["--profile", "x", "snapshot"], {"ABX_PORT": str(PORT)}),
    ("ABX_PROFILE_NAME=x", ["snapshot"], {"ABX_PORT": str(PORT), "ABX_PROFILE_NAME": "x"}),
]


def listening():
    out = subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{PORT}", "-sTCP:LISTEN"], capture_output=True, text=True)
    return out.stdout.split()


def run(binary, argv, env):
    t = time.monotonic()
    p = subprocess.run([binary, *argv], capture_output=True, text=True, env=env, timeout=120)
    return p, time.monotonic() - t


def main():
    assert not listening(), f"port {PORT} in use before the run"
    (S / "fakehome").mkdir(parents=True, exist_ok=True)
    launch = BASE | {"ABX_PORT": str(PORT), "ABX_PROFILE": str(OTHER), "ABX_HOME": str(S / "home-launch")}
    p, _ = run(BRANCH, ["open", "about:blank"], launch)
    print(f"launch: ABX_PORT={PORT} ABX_PROFILE={OTHER} abx open about:blank -> exit={p.returncode} "
          f"{p.stdout.splitlines()[:2]}")
    pids = listening()
    cmdline = subprocess.run(["ps", "-ww", "-o", "command=", "-p", pids[0]], capture_output=True, text=True).stdout
    print(f"listener on {PORT}: pid {pids[0]}, user-data-dir={OTHER}: {f'--user-data-dir={OTHER}' in cmdline}")
    try:
        for build, binary in (("main", MAIN), ("branch", BRANCH)):
            home = S / f"home-{build}"
            home.mkdir(exist_ok=True)
            (home / "profiles.json").write_text(json.dumps({"x": {"dir": str(OTHER), "port": PORT}}))
            for name, argv, extra in CASES:
                if not listening():
                    sys.exit(f"ABORT: nothing listens on {PORT}; a run now would launch a Chrome")
                env = BASE | {"HOME": str(S / "fakehome"), "ABX_HOME": str(home)} | extra
                p, took = run(binary, argv, env)
                shown = " ".join(f"{k}={v}" for k, v in extra.items())
                print(f"\n[{build}] {name}: $ {shown} abx {' '.join(argv)}")
                print(f"exit={p.returncode} seconds={took:.2f}")
                for line in p.stdout.splitlines()[:3]:
                    print(f"  stdout: {line}")
                for line in p.stderr.splitlines()[-1:]:
                    print(f"  stderr: {line}")
                state = home / "agents"
                print(f"  agent state files: {sorted(f.name for f in state.glob('*.json')) if state.exists() else []}")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={OTHER}"])
        time.sleep(1)
        print(f"\nafter pkill: listener on {PORT}: {listening() or 'none'}")


if __name__ == "__main__":
    main()
