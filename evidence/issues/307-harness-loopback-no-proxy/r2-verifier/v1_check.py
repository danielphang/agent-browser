"""#307 r2 verifier: run the rf1 case test_no_harness_call_takes_the_default_proxy (abx/tests/test_it_proxy.py, the
committed function, unmodified) against versions of stealth-check/t_abx.py written to a scratch folder. The worktree's
t_abx.py is never touched: the case reads the module constant HARNESS, which this script points at each version.
Usage, from the worktree root: uv run --project abx python <this file> <scratch dir>"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
SCRATCH = Path(sys.argv[1])
SCRATCH.mkdir(parents=True, exist_ok=True)
H = "stealth-check/t_abx.py"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def merged(other):
    out = subprocess.run(["git", "merge-tree", "--write-tree", "HEAD", other], cwd=ROOT, capture_output=True, text=True)
    tree = out.stdout.splitlines()[0]
    clean = "clean" if out.returncode == 0 else f"CONFLICTS (exit {out.returncode})"
    return git("show", f"{tree}:{H}"), f"merge-tree {tree} {clean}"


spec = importlib.util.spec_from_file_location("case", ROOT / "abx/tests/test_it_proxy.py")
case = importlib.util.module_from_spec(spec)
spec.loader.exec_module(case)

head = git("show", f"HEAD:{H}")
crash_connect = 'devtools/page/{tid}", max_size=None, proxy=None)'
assert head.count(crash_connect) == 1, "mutant anchor moved"
versions = [
    ("branch HEAD", head, "pass"),
    ("origin/main", git("show", f"origin/main:{H}"), "fail"),
    ("HEAD merged with origin/main", *merged("origin/main")[:1], "pass"),
    ("HEAD merged with PR #232 head origin/issue/146-closed-tab-opener", *merged("origin/issue/146-closed-tab-opener")[:1], "fail"),
    ("mutant: crash_renderer's connect without proxy=None", head.replace(crash_connect, 'devtools/page/{tid}", max_size=None)'), "fail"),
    ("mutant: crash_renderer's connect with proxy=True", head.replace(crash_connect, 'devtools/page/{tid}", max_size=None, proxy=True)'), "fail"),
    ("mutant: one added urllib.request.urlopen to /json/version", head + '\nurllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=5)\n', "fail"),
    # Probes past the case's reach: default-proxy paths that are not spelled urlopen or connect.
    ("probe: added urllib.request.build_opener().open (default opener, env proxies)", head + '\nurllib.request.build_opener().open(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=5)\n', "?"),
    ("probe: added urllib.request.urlretrieve", head + '\nurllib.request.urlretrieve(f"http://127.0.0.1:{CDP_PORT}/json/version")\n', "?"),
    ("probe: connect imported under another name, no proxy=None", head + '\nfrom websockets.sync.client import connect as ws_connect\nws_connect("ws://127.0.0.1:1/x")\n', "?"),
]
for label, text in [("HEAD merged with origin/main", merged("origin/main")), ("HEAD merged with PR #232", merged("origin/issue/146-closed-tab-opener"))]:
    print(f"# {label}: {text[1]}")
print(f"# HEAD {git('rev-parse', '--short', 'HEAD').strip()}, origin/main {git('rev-parse', '--short', 'origin/main').strip()}, "
      f"PR #232 head {git('rev-parse', '--short', 'origin/issue/146-closed-tab-opener').strip()}\n")


def lines(text):
    """Informational only (the case decides pass/fail): the lines of the urlopen calls and the proxy=None-less connects."""
    import ast
    calls = [(n, getattr(n.func, "attr", getattr(n.func, "id", None))) for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Call)]
    u = sorted(c.lineno for c, name in calls if name == "urlopen")
    c = sorted(c.lineno for c, name in calls if name == "connect" and not any(
        k.arg == "proxy" and isinstance(k.value, ast.Constant) and k.value.value is None for k in c.keywords))
    return f"urlopen lines {u}; connect without proxy=None lines {c}"


bad = 0
for i, (label, text, want) in enumerate(versions):
    path = SCRATCH / f"t_abx_{i}.py"
    path.write_text(text)
    case.HARNESS = path
    try:
        case.test_no_harness_call_takes_the_default_proxy()
        got, detail = "pass", ""
    except AssertionError as e:
        got, detail = "fail", lines(text)
    ok = "as expected" if want in (got, "?") else "UNEXPECTED"
    bad += ok == "UNEXPECTED"
    print(f"=== {label}\n    case: {got} (expected {want}, {ok}) {detail}")
print(f"\nunexpected results: {bad}")
sys.exit(1 if bad else 0)
