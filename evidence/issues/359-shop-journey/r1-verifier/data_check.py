"""r1 verifier: recompute the task answer and the journey's result counts from products.json alone."""
import json, sys
P = json.load(open(sys.argv[1]))
print("products:", len(P), "ids unique:", len({p["id"] for p in P}) == len(P))
print("fields:", sorted(P[0]))
task = [p for p in P if p["category"] == "Hiking boots" and p["rating"] >= 4 and "Waterproof" in p["features"]
        and 10 in p["sizes"] and p["price"] < 150]
task.sort(key=lambda p: p["price"])
print("task matches (category Hiking boots, rating>=4, Waterproof, size 10, price<150) by price:",
      [(p["id"], p["brand"], p["name"], p["price"], p["rating"]) for p in task])
print("tie on cheapest price:", len(task) > 1 and task[0]["price"] == task[1]["price"])
q = lambda p: all(w in f"{p['brand']} {p['name']} {p['category']}".lower() for w in ["hiking", "boots"])
s1 = [p for p in P if q(p)]
s2 = [p for p in s1 if "Waterproof" in p["features"]]
s3 = [p for p in s2 if 10 in p["sizes"]]
s4 = [p for p in s3 if p["price"] <= 150]
print("counts start, search, +waterproof, +size10, +max150:", [len(P), len(s1), len(s2), len(s3), len(s4)])
print("search hits outside category Hiking boots:", [p["id"] for p in s1 if p["category"] != "Hiking boots"])
srt = sorted(s4, key=lambda p: p["price"])  # JS Array.sort is stable; ties keep featured (id) order
print("sorted by price:", [(p["id"], p["price"], p["rating"]) for p in srt])
print("page 2 (items 9-16):", [(p["id"], f"{p['brand']} {p['name']}") for p in srt[8:16]])
print("cheaper than 37 in the final list with rating>=4:", [p["id"] for p in srt if p["price"] < 118 and p["rating"] >= 4])
names = [f"{p['brand']} {p['name']}" for p in P]
print("duplicate display names:", sorted({n for n in names if names.count(n) > 1}))
print("price ties in final list:", sorted({p["price"] for p in s4 if [x["price"] for x in s4].count(p["price"]) > 1}))
