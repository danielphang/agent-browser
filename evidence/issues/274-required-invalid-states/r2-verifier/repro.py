"""r2 verifier for #274 (from r1-verifier/repro.py; pages now come from argv): the same abx CLI steps against one abx checkout (main or branch), on local pages only.

usage: python3 repro.py <abx project dir> <cdp port> <scratch dir> <base url> <page[:submit button]>...
Throwaway Chrome: ABX_PORT/ABX_PROFILE/ABX_HOME are always set to scratch values, never 9222 or ~/.agent-chrome.
Steps per page: open, snapshot; with a button: click it, snapshot. Prints every command, its exit code and output."""
import os, re, subprocess, sys

ABX, PORT, SCRATCH, BASE = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
assert PORT not in (9222, 9333, 9334, 9335) and ".agent-chrome" not in SCRATCH
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=f"{SCRATCH}/profile", ABX_HOME=f"{SCRATCH}/home",
           ABX_PACE="0", ABX_AGENT="verify274r2")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{('--- stderr' + chr(10) + p.stderr) if p.stderr else ''}",
          flush=True)
    return p.stdout


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


for arg in sys.argv[5:]:
    page, _, button = arg.partition(":")
    print(f"===== {page}")
    abx("open", f"{BASE}/{page}")
    s = abx("snapshot")
    if button:
        abx("click", ref(s, "button", button))
        abx("snapshot")
