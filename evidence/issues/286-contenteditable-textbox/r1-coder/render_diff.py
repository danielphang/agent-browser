"""Render every captured AX fixture in abx/tests with main's format_snapshot and with the branch's, default and --all,
and print a unified diff of each (no diff = identical output).

usage (from the worktree root): uv run --project abx python render_diff.py <main page.py> <branch page.py>"""
import difflib, importlib.util, json, sys, types
from pathlib import Path

import abx


def load(path, name):
    spec = importlib.util.spec_from_file_location(f"abx.{name}", path, submodule_search_locations=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "abx"
    spec.loader.exec_module(mod)
    return mod


main, branch = load(sys.argv[1], "page_main"), load(sys.argv[2], "page_branch")
tests = Path("abx/tests")
for f in sorted(tests.glob("ax_*.json")):
    data = json.loads(f.read_text())
    nodes, frames = (data["page"], {(0, x["owner"]): (k, x["nodes"]) for k, x in enumerate(data["frames"], 1)}) \
        if isinstance(data, dict) else (data, None)
    for all_nodes in (False, True):
        a, b = (m.format_snapshot(nodes, "u", "t", all_nodes=all_nodes, max_chars=10**7, frames=frames).splitlines()
                for m in (main, branch))
        d = list(difflib.unified_diff(a, b, "main", "branch", lineterm="", n=1))
        print(f"== {f.name} all={all_nodes}: {len(a)} lines main, {len(b)} lines branch, "
              f"{'IDENTICAL' if not d else 'DIFFERS'}")
        print("\n".join(d[2:]))
