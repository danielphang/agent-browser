"""What `abx press` sends, or refuses, for the specs of the r1 verifier's RV1-1 and RV1-2, plus lone characters and
chords that must keep working. Run from the worktree root: uv run --project abx python <this file>."""
import subprocess
import sys

from abx import human

SPECS = ["Alt+a", "Alt+e", "Alt+Shift+a", "Meta+Alt+m", "漢", "Meta+漢", "Shift+漢", "Control+漢", "Alt+漢",
         "😀", "Meta+😀", "\xa0", "Meta+\xa0", "é", "Meta+é", "k", "Meta+k", "?", "Meta+?"]
PARSE = "import sys; from abx import cli; cli.parser().parse_args(['press', sys.argv[1]])"


def show(e):
    t = f"{e['type']}:{e['key']!r}:{e['code']}:{e['windowsVirtualKeyCode']}:m{e['modifiers']}"
    return t + (f":text={e['text']!r}" if "text" in e else "")


print("head", subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip())
for spec in SPECS:
    try:
        out = " | ".join(show(e) for e in human.press_key_events(spec))
    except ValueError as err:
        out = f"ValueError: {err}"
    rc = subprocess.run([sys.executable, "-c", PARSE, spec], capture_output=True, text=True)
    err = rc.stderr.strip().splitlines()[-1] if rc.stderr.strip() else ""
    print(f"{spec!r:16} -> {out}\n{'':20}parser exit {rc.returncode} {err}")
