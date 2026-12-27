"""What `abx press` sends, or refuses, for specs that repeat a modifier (finding RR1-1), on origin/main and on the
worktree, plus chords that must keep working. Run from the worktree root:
uv run --project abx python <this file>."""
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

from abx import human as branch

SPECS = ["Meta+T", "Meta+Meta+T", "Meta+Meta+t", "Meta+Meta+,", "Shift+Meta+Shift+T", "Shift+Shift+k",
         "Meta+Meta+ArrowUp", "Shift+Shift+Tab", "Meta+k", "Meta+Shift+k", "Shift+Tab", "Meta+ArrowUp", "?"]
PARSE = "import sys; from abx import cli; cli.parser().parse_args(['press', sys.argv[1]])"

src = subprocess.run(["git", "show", "origin/main:abx/abx/human.py"], capture_output=True, text=True, check=True).stdout
path = Path(tempfile.mkdtemp()) / "human_main.py"
path.write_text(src)
spec = importlib.util.spec_from_file_location("human_main", path)
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)


def show(mod, s):
    try:
        return " | ".join(f"{e['type']}:{e['key']!r}:{e['code']}:m{e['modifiers']}" + (f":text={e['text']!r}" if "text" in e else "")
                          for e in mod.press_key_events(s))
    except ValueError as err:
        return f"ValueError: {err}"


print("head", subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
      "main", subprocess.run(["git", "rev-parse", "--short", "origin/main"], capture_output=True, text=True).stdout.strip())
for s in SPECS:
    rc = subprocess.run([sys.executable, "-c", PARSE, s], capture_output=True, text=True)
    err = rc.stderr.strip().splitlines()[-1] if rc.stderr.strip() else ""
    print(f"{s!r}\n  main:   {show(main, s)}\n  branch: {show(branch, s)}\n  branch parser exit {rc.returncode} {err}")
