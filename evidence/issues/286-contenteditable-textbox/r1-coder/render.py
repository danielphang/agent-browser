"""Render a capture.py JSON ({"page", "frames"}) with abx's format_snapshot, as `abx snapshot` would.

usage: uv run --project abx python render.py <capture.json> [--all]"""
import json, sys
from abx import page

cap = json.load(open(sys.argv[1]))
frames = {(0, f["owner"]): (k, f["nodes"]) for k, f in enumerate(cap["frames"], 1)}
print(page.format_snapshot(cap["page"], "http://127.0.0.1/fields.html", "fields", all_nodes="--all" in sys.argv,
                           frames=frames))
