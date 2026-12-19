"""Coder rf2 (#286): render each AX capture with two page.py files (default and --all, no cap) and print the unified
diff of the outlines, or "identical".

usage (worktree root): uv run --project abx python <this> <old page.py> <new page.py> ax_<page>.json..."""
import difflib, importlib.util, json, sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(f"abx.{name}", path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "abx"
    spec.loader.exec_module(mod)
    return mod


old, new = load(sys.argv[1], "page_old"), load(sys.argv[2], "page_new")
for path in sys.argv[3:]:
    cap = json.load(open(path))
    nodes, frames = (cap, None) if isinstance(cap, list) else (
        cap["page"], {(0, f["owner"]): (k, f["nodes"]) for k, f in enumerate(cap["frames"], 1)})
    for all_nodes in (False, True):
        a, b = (m.format_snapshot(nodes, "u", "t", all_nodes=all_nodes, max_chars=10**7, frames=frames).splitlines()
                for m in (old, new))
        diff = list(difflib.unified_diff(a, b, "old", "new", n=0, lineterm=""))[2:]
        print(f"{path.split('/')[-1]} all={all_nodes}: " + ("identical" if not diff else f"{len(diff)} diff lines"))
        for ln in diff:
            print("  " + ln)
