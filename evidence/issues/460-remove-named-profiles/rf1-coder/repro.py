#!/usr/bin/env python3
"""#460 rf1 coder: r1-verifier/repro.py with any number of builds, so one pair of throwaway Chromes serves main,
the branch before the V460-1 fix and the branch with it. The last build launches the Chromes.

    python3 repro.py <scratch dir> <stealth-check/www> <name>=<abx> ...

Chrome A: CDP 9340, profile <scratch>/other. Chrome B: CDP 9341, profile <scratch>/fakehome/.agent-chrome, which is
the default ~/.agent-chrome of every run below (HOME=<scratch>/fakehome), so no run can reach the real agent profile.
A TCP forwarder on 9343 passes bytes to Chrome B (a Chrome reached through another program, e.g. a tunnel).
Port 9342 has no listener; the cases that use it must exit 2 before any Chrome starts. Page: stealth-check/server.py on 127.0.0.1:8790.
"""
import asyncio
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

S, WWW, BUILDS = Path(sys.argv[1]), sys.argv[2], [a.split("=", 1) for a in sys.argv[3:]]
BRANCH = BUILDS[-1][1]
A, B, FREE, FWD, WEB = 9340, 9341, 9342, 9343, 8790
OTHER, FAKEHOME = S / "other", S / "fakehome"
AGENT = FAKEHOME / ".agent-chrome"
PAGE = f"http://127.0.0.1:{WEB}/fields.html"
BASE = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {"ABX_PACE": "0", "HOME": str(FAKEHOME)}


def listening(port):
    out = subprocess.run(["lsof", "-b", "-nP", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"], capture_output=True, text=True)
    return out.stdout.split()


def run(binary, argv, env):
    t = time.monotonic()
    p = subprocess.run([binary, *argv], capture_output=True, text=True, env=env, timeout=120)
    return p, time.monotonic() - t


def forward(listen, target):
    async def pipe(r, w):
        try:
            while data := await r.read(65536):
                w.write(data)
                await w.drain()
        finally:
            w.close()

    async def handle(r1, w1):
        r2, w2 = await asyncio.open_connection("127.0.0.1", target)
        await asyncio.gather(pipe(r1, w2), pipe(r2, w1), return_exceptions=True)

    async def serve():
        server = await asyncio.start_server(handle, "127.0.0.1", listen)
        async with server:
            await server.serve_forever()

    threading.Thread(target=lambda: asyncio.run(serve()), daemon=True).start()


CASES = [  # (name, argv, env beyond BASE; ABX_HOME is added per build)
    ("1 ABX_PORT alone, Chrome A (another profile) on it", ["snapshot", "--max", "8"], {"ABX_PORT": str(A)}),
    ("1b same, an act: open the page", ["open", PAGE], {"ABX_PORT": str(A)}),
    ("2 ABX_PORT alone, Chrome B (the default ~/.agent-chrome) on it", ["snapshot", "--max", "8"], {"ABX_PORT": str(B)}),
    ("3 ABX_PORT + matching ABX_PROFILE", ["snapshot", "--max", "8"], {"ABX_PORT": str(A), "ABX_PROFILE": str(OTHER)}),
    ("4 ABX_PORT + another ABX_PROFILE", ["snapshot", "--max", "8"],
     {"ABX_PORT": str(A), "ABX_PROFILE": str(S / "elsewhere")}),
    ("5 --profile x (profiles.json maps x to Chrome A)", ["--profile", "x", "snapshot", "--max", "8"],
     {"ABX_PORT": str(A), "ABX_PROFILE": str(OTHER)}),
    ("5b snapshot --profile x", ["snapshot", "--profile", "x"], {"ABX_PORT": str(A), "ABX_PROFILE": str(OTHER)}),
    ("6 ABX_PROFILE_NAME=x with ABX_PORT/ABX_PROFILE for Chrome B", ["snapshot", "--max", "8"],
     {"ABX_PROFILE_NAME": "x", "ABX_PORT": str(B), "ABX_PROFILE": str(AGENT)}),
    ("7 everyday data dir (under HOME=fakehome)", ["snapshot"],
     {"ABX_PORT": str(FREE), "ABX_PROFILE": str(FAKEHOME / "Library/Application Support/Google/Chrome")}),
    ("8 non-numeric ABX_PORT", ["snapshot"], {"ABX_PORT": "93x2", "ABX_PROFILE": str(OTHER)}),
    ("9 empty ABX_PROFILE", ["snapshot"], {"ABX_PORT": str(FREE), "ABX_PROFILE": ""}),
    ("10 ABX_PORT alone, forwarder to Chrome B (which runs the default profile)", ["snapshot", "--max", "8"],
     {"ABX_PORT": str(FWD)}),
    ("10b forwarder, ABX_PORT + ABX_PROFILE=Chrome B's own dir", ["snapshot", "--max", "8"],
     {"ABX_PORT": str(FWD), "ABX_PROFILE": str(AGENT)}),
]


def main():
    for port in (A, B, FREE, FWD, WEB):
        assert not listening(port), f"port {port} in use before the run"
    FAKEHOME.mkdir(parents=True, exist_ok=True)
    web = subprocess.Popen([sys.executable, str(Path(WWW).parent / "server.py"), WWW, str(S / "probe.jsonl"), str(WEB)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        for port, profile in ((A, OTHER), (B, AGENT)):
            # the launch keeps the real HOME: a Chrome started (via `open`) with HOME=fakehome never loads the page
            env = BASE | {"HOME": os.environ["HOME"], "ABX_PORT": str(port), "ABX_PROFILE": str(profile),
                          "ABX_HOME": str(S / "home-launch")}
            p, _ = run(BRANCH, ["open", PAGE], env)
            pid = listening(port)[0]
            cmd = subprocess.run(["ps", "-ww", "-o", "command=", "-p", pid], capture_output=True, text=True).stdout
            print(f"launch {port}: exit={p.returncode} {p.stdout.splitlines()[:2]}; pid {pid}; "
                  f"--user-data-dir={profile} in its command line: {f'--user-data-dir={profile}' in cmd}")
        timing = ("import time, statistics; from abx import chrome\n"
                  "for port in (%d, %d):\n"
                  "    ts = []\n"
                  "    for _ in range(20):\n"
                  "        t = time.perf_counter(); d = chrome.user_data_dir(port); ts.append(time.perf_counter() - t)\n"
                  "    print(f'chrome.user_data_dir({port}) x20: median {statistics.median(ts)*1000:.1f} ms, "
                  "max {max(ts)*1000:.1f} ms, result {d}')" % (A, FREE))
        q = subprocess.run([str(Path(BRANCH).parent / "python"), "-c", timing], capture_output=True, text=True, env=BASE)
        print(q.stdout.strip(), q.stderr.strip()[-300:])
        forward(FWD, B)
        time.sleep(0.5)
        print(f"forwarder on {FWD}: listener pid(s) {listening(FWD)} (this script is pid {os.getpid()})")
        for build, binary in BUILDS:
            home = S / f"home-{build}"
            home.mkdir(exist_ok=True)
            (home / "profiles.json").write_text(json.dumps({"x": {"dir": str(OTHER), "port": A}}))
            for name, argv, extra in CASES:
                if not (listening(A) and listening(B)):
                    sys.exit("ABORT: a Chrome went away; a run now could launch one")
                p, took = run(binary, argv, BASE | {"ABX_HOME": str(home)} | extra)
                shown = " ".join(f"{k}={v!r}" for k, v in extra.items())
                print(f"\n[{build}] {name}\n$ {shown} abx {' '.join(argv)}")
                print(f"exit={p.returncode} seconds={took:.2f}")
                for line in p.stdout.splitlines()[:4]:
                    print(f"  stdout: {line}")
                for line in p.stderr.splitlines()[-1:]:
                    print(f"  stderr: {line}")
                if name.startswith("6 "):
                    q = subprocess.run([str(Path(binary).parent / "python"), str(Path(__file__).parent.parent / "r1-verifier" / "noread.py"),
                                        *argv], capture_output=True, text=True, env=BASE | {"ABX_HOME": str(home)} | extra)
                    print(f"  audit hook, same case in-process: {q.stdout.splitlines()[-2:]}")
                agents = sorted(f.name for f in (home / "agents").glob("*.json")) if (home / "agents").exists() else []
                print(f"  agent state files: {agents}; listener on {FREE}: {listening(FREE) or 'none'}")
    finally:
        web.terminate()
        subprocess.run(["pkill", "-f", f"user-data-dir={S}"])
        time.sleep(1.5)
        print(f"\nafter cleanup: listeners on {A}, {B}, {WEB}: {listening(A) or 'none'}, {listening(B) or 'none'}, "
              f"{listening(WEB) or 'none'}")


if __name__ == "__main__":
    main()
