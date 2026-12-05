"""Repro V1/V2 at the format_snapshot level (no browser): AX nodes shaped like ax-props.txt (r1-verifier)."""
import sys
sys.path.insert(0, "abx")
from abx import page

def n(nid, role, name, children=(), modal=None, parent=None):
    d = {"nodeId": str(nid), "ignored": False, "role": {"value": role}, "name": {"value": name},
         "backendDOMNodeId": nid, "childIds": [str(c) for c in children]}
    if modal is not None:
        d["properties"] = [{"name": "modal", "value": {"type": "boolean", "value": modal}}]
    return d

def page_with(dialog_nodes, top):
    return [n(1, "RootWebArea", "P", [2, top]), n(2, "button", "Book row 1")] + dialog_nodes

cases = {
    "nonmodal <dialog>.show() (modal=false)": page_with(
        [n(10, "dialog", "", [11], modal=False), n(11, "button", "Close chat")], 10),
    "closed offscreen role=dialog drawer (modal=false)": page_with(
        [n(10, "dialog", "Menu drawer", [11], modal=False), n(11, "button", "Close menu")], 10),
    "aria-modal dialog (modal=true)": page_with(
        [n(10, "dialog", "Sign up", [11], modal=True), n(11, "button", "Close modal")], 10),
    "two.html: Outer modal with nested alertdialog": page_with(
        [n(10, "dialog", "Outer", [11, 12], modal=True), n(11, "button", "Outer close"),
         n(12, "alertdialog", "Inner confirm", [13], modal=False), n(13, "button", "Inner OK")], 10),
}
for k, nodes in cases.items():
    print(f"### {k}")
    print(page.format_snapshot(nodes, "http://x", "P"))
    print()
