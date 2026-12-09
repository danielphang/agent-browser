"""Verifier r1 (#286): for every AX node with both `editable` and `focusable` in a capture, print its role, value and
whether its parent AX node is editable. usage: python3 host_parents.py edges/ax_<page>.json ..."""
import json, sys
for f in sys.argv[1:]:
    cap = json.load(open(f))
    for part, nodes in [("page", cap["page"])] + [(f"frame {x['owner']}", x["nodes"]) for x in cap["frames"]]:
        by = {n["nodeId"]: n for n in nodes}
        for n in nodes:
            p = {q["name"]: q["value"].get("value") for q in n.get("properties", [])}
            if p.get("editable") and p.get("focusable"):
                par = by.get(n.get("parentId"), {})
                pp = {q["name"]: q["value"].get("value") for q in par.get("properties", [])}
                print(f"{f} {part}: backend {n.get('backendDOMNodeId')} {n['role']['value']} "
                      f"value={str(n.get('value', {}).get('value'))[:30]!r} | parent {par.get('role', {}).get('value')} "
                      f"backend {par.get('backendDOMNodeId')} editable={pp.get('editable')}")
