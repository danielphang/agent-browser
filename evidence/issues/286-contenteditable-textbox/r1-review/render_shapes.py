"""Render r1-coder/ax_shapes.json (real Chrome 158 capture, incl. a designMode iframe) with the branch's
format_snapshot, to check DESIGN-abx.md's claim that a designMode body is listed 'with its text as the value'."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "abx"))
from abx import page
cap = json.loads((Path(__file__).parent.parent / "r1-coder/ax_shapes.json").read_text())
frames = {(0, f["owner"]): (i + 1, f["nodes"]) for i, f in enumerate(cap["frames"])}
print(page.format_snapshot(cap["page"], "u", "shapes", frames=frames))
