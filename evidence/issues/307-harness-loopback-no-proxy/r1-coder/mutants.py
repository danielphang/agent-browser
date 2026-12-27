"""#307 r1 coder: revert one part of the fix at a time in stealth-check/t_abx.py, run tests/test_it_proxy.py, restore.
Run from the worktree root: uv run --project abx python evidence/issues/307-harness-loopback-no-proxy/r1-coder/mutants.py"""
import subprocess
from pathlib import Path

H = Path("stealth-check/t_abx.py")
FIXED = H.read_text()


def nth(s, old, new, n):
    i = -1
    for _ in range(n):
        i = s.index(old, i + 1)
    return s[:i] + new + s[i + len(old):]


MUTANTS = {
    "every DIRECT.open back to urllib.request.urlopen": lambda s: s.replace("DIRECT.open(", "urllib.request.urlopen("),
    "every proxy=None dropped": lambda s: s.replace("max_size=None, proxy=None)", "max_size=None)"),
    "proxy=None dropped in cdp_main_world_eval only": lambda s: nth(s, "max_size=None, proxy=None)", "max_size=None)", 1),
    "proxy=None dropped in thumb_boxes only": lambda s: nth(s, "max_size=None, proxy=None)", "max_size=None)", 2),
    "proxy=None dropped in crash_renderer only": lambda s: nth(s, "max_size=None, proxy=None)", "max_size=None)", 3),
}
try:
    for name, mutate in MUTANTS.items():
        H.write_text(mutate(FIXED))
        r = subprocess.run(["uv", "run", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider", "tests/test_it_proxy.py"],
                           cwd="abx", capture_output=True, text=True)
        print(f"## mutant: {name}  (exit {r.returncode})")
        print("\n".join(ln for ln in r.stdout.splitlines() if ln.startswith(("FAILED", "PASSED")) or " passed" in ln
                        or " failed" in ln))
finally:
    H.write_text(FIXED)
