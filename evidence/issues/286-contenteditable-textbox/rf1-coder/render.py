"""Coder rf1 (#286): render AX captures with two versions of abx/abx/page.py, default and --all, and print both and a
diff; with --tree, also list every node that has `editable` or `focusable`, with its AX parent's role and editable.

usage (worktree root): uv run --project abx python <this> [--tree] <old page.py> <new page.py> ax_<page>.json..."""
import difflib, importlib.util, json, sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(f"abx.{name}", path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "abx"
    spec.loader.exec_module(mod)
    return mod


def props(n):
    return {q["name"]: q["value"].get("value") for q in n.get("properties", [])}


def tree(cap):
    for part, nodes in [("page", cap["page"])] + [(f"frame {f['owner']}", f["nodes"]) for f in cap["frames"]]:
        by = {n["nodeId"]: n for n in nodes}
        for n in nodes:
            p = props(n)
            if "editable" in p and p.get("focusable"):
                par = by.get(n.get("parentId"), {})
                print(f"  {part}: backend {n.get('backendDOMNodeId')} {n['role']['value']} "
                      f"name={n.get('name', {}).get('value')!r} value={str(n.get('value', {}).get('value'))[:40]!r} | "
                      f"parent {par.get('role', {}).get('value')} ignored={par.get('ignored')} "
                      f"editable={props(par).get('editable')}")


def main(args):
    show_tree = args[0] == "--tree"
    args = args[1:] if show_tree else args
    old, new = load(args[0], "page_old"), load(args[1], "page_new")
    for path in args[2:]:
        cap = json.load(open(path))
        frames = {(0, f["owner"]): (k, f["nodes"]) for k, f in enumerate(cap["frames"], 1)}
        print(f"\n######## {path}")
        if show_tree:
            print("editable+focusable nodes:")
            tree(cap)
        for all_nodes in (False, True):
            a, b = (m.format_snapshot(cap["page"], "u", "t", all_nodes=all_nodes, max_chars=10**7,
                                      frames=frames).splitlines()[1:] for m in (old, new))
            print(f"\n=== all={all_nodes}: old {len(a)} lines, new {len(b)} lines")
            print("--- old"); print("\n".join(a))
            print("--- new"); print("\n".join(b))
            print("--- diff old -> new")
            print("\n".join(list(difflib.unified_diff(a, b, "old", "new", lineterm="", n=0))[2:]) or "(identical)")


main(sys.argv[1:])
