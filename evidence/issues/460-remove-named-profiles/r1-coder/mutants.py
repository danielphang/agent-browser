#!/usr/bin/env python3
"""Each kept check of #460 has a test: break it in a copy of abx/ and run tests/test_profiles.py.

    python3 mutants.py <copy of the branch's abx/ folder>

Each mutant replaces one line of abx/cli.py; the copy is restored after each run. A mutant that no test catches
prints `SURVIVED`.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
CLI = ROOT / "abx" / "cli.py"
MUTANTS = {
    "everyday-dir refusal removed": (
        "    if is_default_data_dir(profile):\n",
        "    if False:\n"),
    "numeric ABX_PORT check removed": (
        '    if "ABX_PORT" in env and not env["ABX_PORT"].isdecimal():\n',
        "    if False:\n"),
    "empty-dir check removed": (
        '    if not (profile := env.get("ABX_PROFILE", "~/.agent-chrome")):\n',
        '    if not (profile := env.get("ABX_PROFILE", "~/.agent-chrome")) and False:\n'),
    "warning line removed": (
        "        if actual and resolved(actual) != resolved(self.profile):\n",
        "        if False:\n"),
    "ABX_PORT-alone exemption put back": (
        "        actual = chrome.user_data_dir(self.port)\n",
        '        actual = None if "ABX_PORT" in self.env and "ABX_PROFILE" not in self.env else chrome.user_data_dir(self.port)\n'),
}
original = CLI.read_text()
for name, (old, new) in MUTANTS.items():
    assert original.count(old) == 1, name
    CLI.write_text(original.replace(old, new))
    try:
        p = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:randomly", "tests/test_profiles.py"], cwd=ROOT,
                           capture_output=True, text=True)
    finally:
        CLI.write_text(original)
    failed = [l.split(" ")[1] for l in p.stdout.splitlines() if l.startswith("FAILED ")]
    summary = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr.strip()[-200:]
    print(f"{'CAUGHT' if failed else 'SURVIVED'} {name}: {summary}")
    for f in failed:
        print(f"  {f}")
p = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_profiles.py"], cwd=ROOT, capture_output=True, text=True)
print(f"unmutated: {p.stdout.strip().splitlines()[-1]}")
