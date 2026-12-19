"""Render every ax_*.json fixture in <fixtures dir> with the format_snapshot of the abx package found first on sys.path
(default and --all) and print JSON {"<file> all=<bool>": text}. Run once with main's package, once with the branch's.
usage: python3 render_fixtures.py <abx project dir> <fixtures dir>"""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from abx import page
print(page.__file__, file=sys.stderr)
out = {}
for f in sorted(Path(sys.argv[2]).glob("ax_*.json")):
    cap = json.loads(f.read_text())
    nodes, frames = (cap, None) if isinstance(cap, list) else (
        cap["page"], {(0, fr["owner"]): (i + 1, fr["nodes"]) for i, fr in enumerate(cap["frames"])})
    for all_nodes in (False, True):
        out[f"{f.name} all={all_nodes}"] = page.format_snapshot(nodes, "u", "t", all_nodes=all_nodes, frames=frames)
print(json.dumps(out, indent=1, ensure_ascii=False))
