"""#172 r2 verifier repro (r1-verifier/repro.py plus the empty-dir cases of the rf1 fix wave), run once per tree (main, branch): `uv run --project <tree>/abx python repro.py <tree>`.

Calls the tree's real profile_settings and the real chrome.ensure argv builder (subprocess.run, ws_url, sleep and
focus helpers stubbed, so no Chrome starts). For each case prints what abx decides, and for a launch the dir Chrome
(started by `open`, cwd /) would open, and whether that dir is the everyday Chrome data dir.
"""
import os
import sys
import tempfile
from pathlib import Path

tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "abx"))
from abx import chrome, cli  # noqa: E402

home = Path(tempfile.mkdtemp(prefix="abx172-home-"))
(home / "profiles.json").write_text('{"work": {"dir": "rel", "port": 9336}, "blank": {"dir": "", "port": 9337}}')
scratch_cwd = Path(tempfile.mkdtemp(prefix="abx172-cwd-")).resolve()
default_rel = str(chrome.DEFAULT_DATA_DIR.relative_to("/"))


def launch_argv(profile, port):
    calls, answers = [], iter([OSError("closed"), "ws://stub"])

    def ws_url(_):
        a = next(answers)
        if isinstance(a, Exception):
            raise a
        return a
    saved = chrome.ws_url, chrome.subprocess.run, chrome.time.sleep, chrome.frontmost, chrome.restore_front
    chrome.ws_url, chrome.subprocess.run = ws_url, lambda argv, **k: calls.append(argv)
    chrome.time.sleep, chrome.frontmost, chrome.restore_front = (lambda s: None), (lambda: None), (lambda *a: None)
    ticks, mono = iter(range(0, 10**6, 10)), chrome.time.monotonic
    chrome.time.monotonic = lambda: next(ticks)  # the 2 s restore loop ends at once
    try:
        chrome.ensure(port, profile)
    finally:
        chrome.ws_url, chrome.subprocess.run, chrome.time.sleep, chrome.frontmost, chrome.restore_front = saved
        chrome.time.monotonic = mono
    return calls[0]


def case(label, env, name=None, cwd=scratch_cwd):
    os.chdir(cwd)
    try:
        profile, port, agent = cli.profile_settings(env, name, home)
    except cli.Fail as e:
        print(f"{label}\n    cwd={cwd} -> Fail(code {e.code}): {e}")
        return
    except Exception as e:
        print(f"{label}\n    cwd={cwd} -> CRASH {type(e).__name__}: {e}")
        return
    argv = launch_argv(profile, port)
    flag = next(a for a in argv if a.startswith("--user-data-dir="))
    udd = flag.split("=", 1)[1]
    chrome_dir = os.path.normpath(os.path.join("/", udd))  # Chrome's cwd is / (open -na)
    print(f"{label}\n    cwd={cwd} -> guard passed; port={port!r} agent={agent}; argv {flag}\n"
          f"    dir Chrome opens (from cwd /): {chrome_dir}; everyday data dir: {cli.is_default_data_dir(chrome_dir)}")


print(f"tree={tree}")
for v in ["92x2", "", "9²22", " 9222", "9222\n", "+9222", "9_222", "٩٢٢٢", "0", "99999"]:
    # ABX_PROFILE set to a scratch dir so a passing case never names a real profile
    case(f"ABX_PORT={v!r} (no name)", {"ABX_PORT": v, "ABX_PROFILE": str(scratch_cwd / "p")})
for v in ["92x2", "9²22", "9336", " 9336"]:
    case(f"ABX_PORT={v!r} with --profile work", {"ABX_PORT": v}, name="work")
case("ABX_PROFILE='rel'", {"ABX_PROFILE": "rel", "ABX_PORT": "9399"})
case("profiles.json work.dir='rel'", {}, name="work")
case("ABX_PROFILE=<default data dir relative to />, cwd scratch", {"ABX_PROFILE": default_rel, "ABX_PORT": "9399"})
case("ABX_PROFILE=<default data dir relative to />, cwd /", {"ABX_PROFILE": default_rel, "ABX_PORT": "9399"}, cwd=Path("/"))
case("ABX_PROFILE='../x'", {"ABX_PROFILE": "../x", "ABX_PORT": "9399"})
case("ABX_PROFILE=''", {"ABX_PROFILE": "", "ABX_PORT": "9399"})
case("ABX_PROFILE='~/.agent-chrome-x' (home-relative, unchanged)", {"ABX_PROFILE": "~/.agent-chrome-x", "ABX_PORT": "9399"})
case("ABX_PROFILE=absolute with '..' (must reach Chrome byte for byte)",
     {"ABX_PROFILE": str(scratch_cwd / "a" / ".." / "b"), "ABX_PORT": "9399"})
case("defaults (no env)", {})
# r2: the rf1 fix wave's cases (empty profile dir from each source)
case("profiles.json blank.dir='' (--profile blank)", {}, name="blank")
case("profiles.json blank.dir='' with ABX_PROFILE=''", {"ABX_PROFILE": ""}, name="blank")
case("profiles.json blank.dir='' with ABX_PROFILE='.' (resolves equal)", {"ABX_PROFILE": "."}, name="blank")
case("ABX_PROFILE=' ' (whitespace, not empty)", {"ABX_PROFILE": " ", "ABX_PORT": "9399"})
case("ABX_PROFILE='.' (explicit cwd)", {"ABX_PROFILE": ".", "ABX_PORT": "9399"})
