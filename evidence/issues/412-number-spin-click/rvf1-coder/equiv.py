"""RV412-1 equivalence: HEAD's thumb_boxes and text_areas against this round's shadow_boxes, on the same loads of
rangethumb.html and numberfield.html in one throwaway Chrome. Each helper's source is cut from its t_abx.py with ast.

usage: equiv.py <worktree> <old t_abx.py> <cdp port> <web port> <scratch dir>
"""
import ast, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

WT, OLD, PORT, WEB, SCRATCH = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5])
ENV = dict(os.environ, ABX_PORT=PORT, ABX_PROFILE=str(SCRATCH / "profile"), ABX_HOME=str(SCRATCH / "home"),
           ABX_PACE="0", ABX_AGENT="rvf1")


def helpers(path, names):
    tree = ast.parse(path.read_text())
    ns = {"json": json, "CDP_PORT": int(PORT), "DIRECT": urllib.request.build_opener(urllib.request.ProxyHandler({}))}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module([node], []), str(path), "exec"), ns)
    return [ns[n] for n in names]


thumb_boxes, text_areas = helpers(OLD, ["thumb_boxes", "text_areas"])
(shadow_boxes,) = helpers(WT / "stealth-check" / "t_abx.py", ["shadow_boxes"])


def abx(*a):
    p = subprocess.run(["uv", "run", "-q", "--project", str(WT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, timeout=120)
    return p.returncode, (p.stdout.splitlines() or [""])[0]


same = []
for page in ("rangethumb.html", "numberfield.html"):
    for load in range(2):
        print(f"open {page} load={load}: {abx('open', f'http://127.0.0.1:{WEB}/{page}?tag=rvf1{load}')}")
        for old, part in ((thumb_boxes, "thumb"), (text_areas, "editing-view-port")):
            a, b = old(page), shadow_boxes(page, part)
            same.append(a == b)
            print(f"  {old.__name__}({page!r}) = {json.dumps(a)}")
            print(f"  shadow_boxes({page!r}, {part!r}) = {json.dumps(b)}")
            print(f"  equal={a == b}")
print(f"SUMMARY: {sum(same)} of {len(same)} pairs equal")
sys.exit(0 if all(same) else 1)
