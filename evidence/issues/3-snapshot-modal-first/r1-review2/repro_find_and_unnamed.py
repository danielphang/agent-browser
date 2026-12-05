"""Unit-level repro (no browser): format_snapshot on hand-made AX trees, branch vs origin/main page.py.
Usage: uv run --project <abx project> python repro_find_and_unnamed.py"""
from abx import page

def n(i, role, name, kids, props=None, parent=None):
    d = {"nodeId": str(i), "role": {"value": role}, "backendDOMNodeId": i, "childIds": [str(k) for k in kids]}
    if name: d["name"] = {"value": name}
    if props: d["properties"] = props
    return d

MODAL = [{"name": "modal", "value": {"type": "boolean", "value": True}}]
# page: root -> [button Add to cart, modal dialog "Sign up" -> button Close]
nodes = [n(1, "RootWebArea", "Shop", [2, 3]), n(2, "button", "Add to cart", []),
         n(3, "dialog", "Sign up", [4], MODAL), n(4, "button", "Close", [])]
print("== A. modal open, --find 'add to cart' (has find kw: %s)" % ("find" in page.format_snapshot.__code__.co_varnames))
try:
    print(page.format_snapshot(nodes, "u", "t", find="add to cart"))
except TypeError as e:
    print("TypeError", e)
# page with an unnamed non-modal dialog (e.g. a <div role=dialog> chat widget shell) and no modal
nodes2 = [n(1, "RootWebArea", "Shop", [2, 3]), n(2, "button", "Add to cart", []), n(3, "dialog", "", [5]),
          n(5, "generic", "", [])]
print("== B. unnamed non-modal dialog, default snapshot")
print(page.format_snapshot(nodes2, "u", "t"))
