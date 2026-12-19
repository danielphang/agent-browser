"""Coder rf1 (#286): for each capture, the lines main's snapshot has that the fix's lacks (indentation ignored), and,
for each such StaticText, whether its text is inside a textbox value the fix shows whole (so nothing is lost) and
whether `--find <that text>` on the fix still lists a line.

usage (worktree root): uv run --project abx python <this> <main page.py> <fix page.py> ax_<page>.json..."""
import importlib.util, json, re, sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(f"abx.{name}", path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "abx"
    spec.loader.exec_module(mod)
    return mod


old, new = load(sys.argv[1], "page_old"), load(sys.argv[2], "page_new")
for path in sys.argv[3:]:
    cap = json.load(open(path))
    frames = {(0, f["owner"]): (k, f["nodes"]) for k, f in enumerate(cap["frames"], 1)}
    for all_nodes in (False, True):
        a, b = ([ln.strip() for ln in m.format_snapshot(cap["page"], "u", "t", all_nodes=all_nodes, max_chars=10**7,
                                                        frames=frames).splitlines()[1:]] for m in (old, new))
        whole = [m[1] for ln in b if (m := re.match(r'- textbox ".*?" = "(.*)" \[', ln)) and not m[1].endswith("…")]
        lost = [ln for ln in a if ln not in b]
        print(f"{path.split('/')[-1]} all={all_nodes}: main {len(a)} lines, fix {len(b)}; main lines the fix lacks:")
        for ln in lost:
            m = re.match(r'- StaticText "(.*)" \[', ln)
            where = ("in a whole textbox value" if m and any(m[1] in v for v in whole) else "NOT in a whole value")
            found = m and new.format_snapshot(cap["page"], "u", "t", all_nodes=all_nodes, find=m[1], max_chars=10**7,
                                              frames=frames).splitlines()[1:2]
            print(f"  {ln}   <- {where + '; --find on the fix: ' + found[0].strip() if m else 'not StaticText'}")
