"""Reviewer's own check of products.json against the task and the scripted journey (index.html's matches())."""
import json, sys
ps = json.load(open(sys.argv[1]))
print("products:", len(ps), "ids unique:", len({p["id"] for p in ps}) == len(ps))
task = [p for p in ps if p["category"] == "Hiking boots" and "Waterproof" in p["features"] and 10 in p["sizes"]
        and p["price"] < 150 and p["rating"] >= 4]
task.sort(key=lambda p: (p["price"], p["id"]))
print("task matches (cheapest first):", [(p["id"], p["price"], p["rating"]) for p in task])
print("cheapest unique:", len(task) > 0 and (len(task) == 1 or task[0]["price"] < task[1]["price"]), "answer id:", task[0]["id"])
words = ["hiking", "boots"]
q = [p for p in ps if all(w in f"{p['brand']} {p['name']} {p['category']}".lower() for w in words)]
wp = [p for p in q if "Waterproof" in p["features"]]
s10 = [p for p in wp if 10 in p["sizes"]]
mx = [p for p in s10 if p["price"] <= 150]
srt = sorted(mx, key=lambda p: p["price"])  # JS sort is stable: ties keep featured (id) order
print("counts:", len(ps), len(q), len(wp), len(s10), len(mx))
print("sorted:", [(i + 1, p["id"], p["price"], p["rating"]) for i, p in enumerate(srt)])
print("page 2:", [(p["id"], p["brand"] + " " + p["name"], p["price"], p["rating"]) for p in srt[8:16]])
print("price ties in journey list:", sorted({p["price"] for p in srt if sum(x["price"] == p["price"] for x in srt) > 1}))
print("4-star on page 1:", [(p["id"], p["price"], p["rating"]) for p in srt[:8] if p["rating"] >= 4])
print("exactly $150 in journey list:", [(p["id"], p["rating"]) for p in mx if p["price"] == 150])
print("non-hiking-boot items matching 'hiking boots' words:", [p["id"] for p in q if p["category"] != "Hiking boots"])
