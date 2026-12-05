"""R1 (review): a closed off-canvas nav drawer (role=dialog, AX modal=false, not ignored -- as on
r1-verifier/www/offscreen.html, ax-props.txt) with many links, last in the DOM, is hoisted ahead of the page and
spends the default 12000-char cap; the page's own content is then cut off. Run with the abx package on sys.path
(argv[1] = path to the abx project dir to import page.py from)."""
import sys
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[1] + "/tests")
from abx import page
from test_snapshot import n, URL

nodes = [n(1, "RootWebArea", "Shop", 1, [2]), n(2, "none", "", 2, [], ignored=True, parent=1)]
kids = nodes[1]["childIds"]
for i in range(100, 260):                      # page content: 160 result buttons
    kids.append(str(i)); nodes.append(n(i, "button", f"Add result {i} to cart", i, [], parent=2))
kids.append("5000")                            # closed drawer, last in DOM, modal=false
nodes.append(n(5000, "dialog", "Menu drawer", 5000, list(range(5001, 5300)), parent=2))
nodes[-1]["properties"] = [{"name": "modal", "value": {"type": "boolean", "value": False}}]
for i in range(5001, 5300):
    nodes.append(n(i, "link", f"Category {i}", i, [], url=f"https://shop.example/c/{i}", parent=5000))
out = page.format_snapshot(nodes, URL, "Shop")     # default cap
ls = out.split("\n")
print("line1:", ls[1]); print("last:", ls[-1])
print("page buttons shown:", sum('button "Add result' in l for l in ls), "of 160")
print("drawer links shown:", sum('link "Category' in l for l in ls), "of 299")
print("behind note:", any("behind it" in l for l in ls))
