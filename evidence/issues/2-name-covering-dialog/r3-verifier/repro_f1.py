"""F1 at the unit level: the hit node is the TARGET'S OWN ancestor (target has pointer-events:none, its full-height
wrapper #app is hit and spans the viewport, so the caller passes backdrop=True). Nothing covers the target, yet the
page-wide fallback names an unrelated visible cookie dialog. Run: cd abx && uv run python ../<this file>"""
from abx import page
def n(i, role, name, parent=None, kids=(), ignored=False):
    x = {"nodeId": str(i), "backendDOMNodeId": i, "role": {"value": role}, "name": {"value": name},
         "childIds": [str(k) for k in kids], "ignored": ignored}
    if parent: x["parentId"] = str(parent)
    return x
nodes = [n(1, "RootWebArea", "penone", None, [2, 4]),
         n(2, "generic", "", 1, [3], ignored=True),          # #app, min-height:100vh — the hit node
         n(3, "link", "Target link", 2),                     # pointer-events:none
         n(4, "dialog", "Cookie preferences", 1, [5]),       # non-modal, bottom-left
         n(5, "button", "Close", 4)]
print("hit=#app (holds target), backdrop=True  ->", page.describe_cover(nodes, 2, target=3, backdrop=True))
print("hit=#app (holds target), backdrop=False ->", page.describe_cover(nodes, 2, target=3, backdrop=False))
