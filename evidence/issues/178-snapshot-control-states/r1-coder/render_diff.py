"""Render each captured AX tree with two versions of page.py's format_snapshot (default and --all) and print every
line that differs. usage: uv run --project abx python render_diff.py <old page.py> <capture dir> [<new page.py>]
(new: the checked-out abx.page)."""
import difflib, importlib.util, json, sys
from pathlib import Path
from abx import page as branch


def load(path):
    spec = importlib.util.spec_from_file_location(f"page_{abs(hash(path))}", path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "abx"
    spec.loader.exec_module(mod)
    return mod


old, new = load(sys.argv[1]), load(sys.argv[3]) if len(sys.argv) > 3 else branch
changed = 0
for f in sorted(Path(sys.argv[2]).glob("*.json")):
    nodes = json.loads(f.read_text())
    for all_nodes in (False, True):
        kw = dict(all_nodes=all_nodes, max_chars=10**9)
        a = old.format_snapshot(nodes, "u", f.stem, **kw).splitlines()
        b = new.format_snapshot(nodes, "u", f.stem, **kw).splitlines()
        d = [ln for ln in difflib.unified_diff(a, b, "old", "new", n=1, lineterm="")]
        print(f"== {f.name} {'--all' if all_nodes else 'default'}: {len(a)} -> {len(b)} lines"
              + ("" if d else " (identical)"))
        changed += bool(d)
        for ln in d[2:]:
            print("   " + ln)
print(f"{changed} renders differ")
