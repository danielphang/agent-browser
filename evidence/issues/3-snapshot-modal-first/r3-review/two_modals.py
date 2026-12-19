"""R3-review: a closed drawer that keeps aria-modal=true (AX modal, accepted in DECISIONS.md fix wave 2) earlier in the
DOM, plus the real open modal last in the DOM (the issue's Baylands shape). Does the real modal's close button survive?"""
import sys
sys.path.insert(0, "abx/tests"); sys.path.insert(0, "abx")
from test_snapshot import big_fixture, n, modal_prop, dialog_fixture, URL, find
from abx import page

for max_chars in (12000, 4000):
    nodes = dialog_fixture(k=100)            # page of 100 buttons, open modal 9000 last in the DOM (modal=True)
    root_children = nodes[1]["childIds"]
    root_children.insert(0, "5000")          # drawer first in the DOM (header drawer), still aria-modal=true
    drawer = n(5000, "dialog", "Menu drawer", 5000, list(range(5001, 5300)), parent=2)
    drawer["properties"] = modal_prop()
    nodes += [drawer] + [n(i, "link", f"Category {i}", i, [], url=f"https://shop.example/c/{i}", parent=5000)
                         for i in range(5001, 5300)]
    out = page.format_snapshot(nodes, URL, "Shop", max_chars=max_chars)
    ls = out.splitlines()
    print(f"== max_chars={max_chars}: {len(ls)} lines, {len(out)} chars")
    print("line1:", ls[1])
    print("'Close modal' lines:", len(find(out, "button", "Close modal")))
    print("'Sign up for offers' dialog lines:", len(find(out, "dialog", "Sign up for offers")))
    note = next((i for i, l in enumerate(ls) if "behind it" in l), None)
    print("line before note:", ls[note - 1] if note else None)
    print("last line:", ls[-1])
