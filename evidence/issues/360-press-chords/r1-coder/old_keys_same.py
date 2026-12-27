"""Main-vs-branch regression run for `press`: every key spec main accepts sends the same events on the branch.

    uv run --project abx python old_keys_same.py <worktree> <main-ref>

Specs: each of main's 13 named keys alone and after every ordered selection of 1 to 4 distinct modifiers (Alt,
Control, Meta, Shift), 65 per key. main's human.py is loaded from `git show <main-ref>:abx/abx/human.py`; the
branch's from the worktree. Prints the counts and every spec whose events differ; exit 1 if any differ."""
import importlib.util
import itertools
import subprocess
import sys
import tempfile
from pathlib import Path

root, ref = Path(sys.argv[1]).resolve(), sys.argv[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


src = subprocess.run(["git", "-C", str(root), "show", f"{ref}:abx/abx/human.py"], capture_output=True, text=True,
                     check=True).stdout
main_file = Path(tempfile.mkdtemp()) / "human_main.py"
main_file.write_text(src)
main, branch = load("human_main", main_file), load("human_branch", root / "abx" / "abx" / "human.py")

specs = [name if not mods else "+".join(mods + (name,))
         for name in main._NAMED
         for n in range(5) for mods in itertools.permutations(("Alt", "Control", "Meta", "Shift"), n)]
same, differ = 0, []
for s in specs:
    a = main.press_key_events(s)
    try:
        b = branch.press_key_events(s)
    except ValueError as e:
        b = f"ValueError: {e}"
    if a == b:
        same += 1
    else:
        differ.append((s, a, b))
print(f"main {ref}: {len(main._NAMED)} named keys; {len(specs)} specs main accepts")
print(f"same events on the branch: {same}; different: {len(differ)}")
for s, a, b in differ:
    print(f"DIFF {s!r}\n  main:   {a}\n  branch: {b}")
sys.exit(1 if differ else 0)
