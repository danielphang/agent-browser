"""#177 review fix wave 1: run tests against a copy of abx/ (working tree) with one mutation applied to chrome.py.
Usage: python3 mutate.py <worktree> <scratch dir> <mutation|none> <pytest args...>
Exit: pytest's exit code; 3 if the mutation's text is not in chrome.py exactly once."""
import shutil
import subprocess
import sys
from pathlib import Path

MUTATIONS = {
    "launch-every-refusal": ("            if before is None:\n", "            if True:\n"),  # R1
    "drop-oserror-reraise": ("    except OSError:\n        raise\n", ""),  # R2, before the fix
    "drop-hangup-reraise": ("    except http.client.RemoteDisconnected:\n        raise\n", ""),  # R2, after it
}

worktree, scratch, name, args = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4:]
copy = scratch / f"mut-{name}"
shutil.rmtree(copy, ignore_errors=True)
shutil.copytree(worktree / "abx", copy / "abx", ignore=shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache"))
source = copy / "abx" / "abx" / "chrome.py"
if name != "none":
    old, new = MUTATIONS[name]
    text = source.read_text()
    if text.count(old) != 1:
        print(f"mutation {name}: {old!r} occurs {text.count(old)} times in chrome.py")
        sys.exit(3)
    source.write_text(text.replace(old, new))
print(f"# mutation: {name}")
print(subprocess.run(["diff", "-u", str(worktree / "abx/abx/chrome.py"), str(source)], capture_output=True,
                     text=True).stdout.replace(str(scratch), "<scratch>").replace(str(worktree), "<worktree>"))
print(f"$ cd <scratch>/mut-{name}/abx && uv run pytest {' '.join(args)}", flush=True)
sys.exit(subprocess.run(["uv", "run", "--quiet", "pytest", *args], cwd=copy / "abx").returncode)
