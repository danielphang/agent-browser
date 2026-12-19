"""Coder rf1 (#286): `snapshot --find NEEDLE` (format_snapshot(find=...)) on a capture with two page.py versions.

usage (worktree root): uv run --project abx python <this> <old page.py> <new page.py> <ax_page.json> NEEDLE..."""
import importlib.util, json, sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(f"abx.{name}", path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "abx"
    spec.loader.exec_module(mod)
    return mod


old, new = load(sys.argv[1], "page_old"), load(sys.argv[2], "page_new")
cap = json.load(open(sys.argv[3]))
frames = {(0, f["owner"]): (k, f["nodes"]) for k, f in enumerate(cap["frames"], 1)}
for needle in sys.argv[4:]:
    for label, m in (("old", old), ("new", new)):
        out = m.format_snapshot(cap["page"], "u", "t", find=needle, max_chars=10**7, frames=frames).splitlines()[1:]
        print(f"--find {needle!r} {label}:")
        print("\n".join("  " + ln for ln in out))
