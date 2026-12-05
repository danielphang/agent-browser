"""R3-review: the moved modal block is cut at max_chars//2 even when the whole snapshot would fit in max_chars.
Case: a short page (10 buttons) and one real open modal (aria-modal) with 150 options (e.g. a cookie-preferences or
store-picker modal), its Close button last. Total is well under the default 12000 cap, so origin/main shows it all."""
import subprocess, sys
sys.path.insert(0, "abx/tests"); sys.path.insert(0, "abx")
from test_snapshot import big_fixture, n, modal_prop, URL, find
from abx import page

nodes = big_fixture(10)
nodes[1]["childIds"].append("9000")
m = n(9000, "dialog", "Choose a store", 9000, list(range(9001, 9151)) + [9200], parent=2)
m["properties"] = modal_prop()
nodes += [m] + [n(i, "radio", f"Store location number {i}", i, [], parent=9000) for i in range(9001, 9151)]
nodes += [n(9200, "button", "Close modal", 9200, [], parent=9000)]
out = page.format_snapshot(nodes, URL, "Shop")          # default cap 12000
print(f"branch: {len(out)} chars (cap 12000); 'Close modal' lines: {len(find(out, 'button', 'Close modal'))}; "
      f"truncated: {'truncated' in out}")
print("branch line before note:", [l for l in out.splitlines() if 'truncated' in l])
