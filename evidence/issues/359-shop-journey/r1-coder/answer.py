"""Read stealth-check/www/shop/products.json and print, with filters written here (independent of the page's script):
the task's answer, the "N results" count after each step of check_shop's journey, page 2 of the final list, and for each
step left out, the count and whether the answer is still on page 2.

    python3 answer.py <worktree>"""
import json
import sys
from pathlib import Path

PER_PAGE = 8
products = json.loads((Path(sys.argv[1]) / "stealth-check" / "www" / "shop" / "products.json").read_text())
label = {p["id"]: f'{p["id"]} {p["brand"]} {p["name"]} ${p["price"]} {p["rating"]}' for p in products}

task = [p for p in products if p["category"] == "Hiking boots" and "Waterproof" in p["features"]
        and 10 in p["sizes"] and p["price"] < 150 and p["rating"] >= 4]
task.sort(key=lambda p: p["price"])
print("task matches by price:", [label[p["id"]] for p in task])
assert task[0]["price"] < task[1]["price"], "tie for cheapest"
print("answer:", label[task[0]["id"]])

STEPS = [("search hiking boots", lambda p: all(w in f'{p["brand"]} {p["name"]} {p["category"]}'.lower()
                                                  for w in ("hiking", "boots"))),
         ("Waterproof", lambda p: "Waterproof" in p["features"]),
         ("size 10", lambda p: 10 in p["sizes"]),
         ("max 150", lambda p: p["price"] <= 150)]


def run(steps, sort=True):
    rows = [p for p in products if all(f(p) for _, f in steps)]
    rows.sort(key=(lambda p: (p["price"], p["id"])) if sort else (lambda p: p["id"]))
    return rows


counts = [len(products)] + [len(run(STEPS[:i + 1], sort=False)) for i in range(len(STEPS))]
print("counts: start, then after each step:", counts)
final = run(STEPS)
page2 = final[PER_PAGE:2 * PER_PAGE]
print("page 2 sorted by price:", [label[p["id"]] for p in page2])
print("featured order, position of 37:", [p["id"] for p in run(STEPS, sort=False)].index(37) + 1)
for name, _ in STEPS:
    rows = run([s for s in STEPS if s[0] != name])
    print(f"without {name}: {len(rows)} results, 37 on page 2: {37 in [p['id'] for p in rows[PER_PAGE:2 * PER_PAGE]]}")
rows = run(STEPS, sort=False)
print(f"without the sort: {len(rows)} results, 37 on page 2: {37 in [p['id'] for p in rows[PER_PAGE:2 * PER_PAGE]]}")
