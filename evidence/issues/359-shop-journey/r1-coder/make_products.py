"""Write stealth-check/www/shop/products.json: 60 products in which id 37 alone answers "the cheapest 4-star waterproof
hiking boot under $150 in size 10".

    python3 make_products.py <worktree>

Groups of hiking boots (30): FINAL are waterproof, come in size 10 and cost at most $150 (12; sorted by price the first
9 are under 4 stars, so the answer is the 10th, on page 2 of 8 per page); PRICEY are FINAL but over $150 (4); NO_TEN
are waterproof without size 10 (4); DRY are not waterproof (10). Each decoy group holds a 4-star boot cheaper than the
answer where it can, so each step of the task changes the answer. The other 30 products are other categories, among
them a cheap 4.7-star waterproof trail runner in size 10."""
import json
import random
import sys
from pathlib import Path

BRANDS = ["Alder", "Basalt", "Cairn", "Dunlin", "Esker", "Fell", "Gorse", "Heath"]
TEN = [[7, 8, 9, 10, 11, 12], [8, 9, 10, 11, 12, 13], [6, 7, 8, 9, 10, 11], [9, 10, 11, 12]]
NO10 = [[6, 7, 8, 9], [7, 8, 9, 11, 12], [11, 12, 13], [6, 7, 8, 9, 11]]
# (name, price, rating, waterproof, sizes, extra features)
FINAL = [("Scree Low WP", 59, 2.9), ("Pathway Mid WP", 64, 3.2), ("Bramble WP", 69, 3.5), ("Moorland Mid WP", 74, 2.7),
         ("Larch Trek WP", 79, 3.8), ("Tarn Mid WP", 85, 3.4), ("Gully WP", 89, 3.9), ("Heather Hike WP", 95, 3.6),
         ("Saddle Mid WP", 112, 3.6), ("Ridgeline Mid WP", 118, 4.3), ("Summit Pro WP", 129, 4.5),
         ("Corrie Trek WP", 142, 3.9)]
PRICEY = [("Alpine Guide GTX", 165, 4.8), ("Cornice Mid GTX", 179, 4.6), ("Glacier Trek GTX", 189, 4.4),
          ("Expedition Hi GTX", 210, 4.7)]
NO_TEN = [("Fernside Mid WP", 99, 4.6), ("Brook Low WP", 105, 4.1), ("Mistral Mid WP", 72, 3.3),
          ("Highfold WP", 138, 4.4)]
DRY = [("Dale Walker", 88, 4.4), ("Bracken Low", 55, 3.9), ("Rowan Mid", 62, 4.2), ("Hollow Trek", 97, 4.0),
       ("Crag Leather", 120, 3.7), ("Overland Mid", 135, 4.5), ("Wayfarer Hi", 149, 3.8), ("Beacon Leather", 158, 4.1),
       ("Granite Classic", 175, 4.3), ("Sorrel Low", 68, 3.1)]
RUNNERS = [("Swift Trail WP", 79, 4.7, True), ("Fleet Trail", 95, 4.2, False), ("Contour Runner", 110, 4.0, False),
           ("Streamline WP", 132, 4.4, True), ("Hare Trail", 70, 3.6, False), ("Ascent Runner", 145, 4.6, False),
           ("Pebble Dash", 84, 3.9, False), ("Wildfire Trail", 120, 4.1, False), ("Ember Runner", 99, 3.5, False),
           ("Skyline Trail GTX", 160, 4.5, True), ("Gale Runner", 89, 4.0, False), ("Drift Trail", 105, 3.8, False),
           ("Cinder Runner", 76, 3.3, False), ("Vista Trail WP", 118, 4.2, True)]
SANDALS = [("River Sandal", 45, 4.1), ("Canyon Sandal", 55, 3.8), ("Delta Slide", 35, 3.5), ("Reef Strap", 60, 4.3),
           ("Lagoon Sandal", 50, 3.9), ("Shoal Sandal", 65, 4.0), ("Estuary Slide", 40, 3.4), ("Creek Sandal", 90, 4.6)]
APPROACH = [("Slab Approach", 120, 4.2), ("Chimney Pro", 150, 4.5), ("Arete Approach", 135, 3.9),
            ("Talus Approach", 98, 3.7), ("Boulder Approach", 110, 4.0), ("Pinnacle Approach", 170, 4.6),
            ("Ledge Approach", 125, 4.1), ("Spire Approach", 145, 4.3)]


def main(root):
    rng = random.Random(359)
    items = ([("Hiking boots", n, p, r, ["Waterproof"], rng.choice(TEN)) for n, p, r in FINAL]
             + [("Hiking boots", n, p, r, ["Waterproof", "Insulated"], rng.choice(TEN)) for n, p, r in PRICEY]
             + [("Hiking boots", n, p, r, ["Waterproof"], rng.choice(NO10)) for n, p, r in NO_TEN]
             + [("Hiking boots", n, p, r, ["Vegan"] if i % 3 == 0 else [], rng.choice(TEN + NO10))
                for i, (n, p, r) in enumerate(DRY)]
             + [("Trail runners", n, p, r, ["Waterproof"] if wp else ["Vegan"], rng.choice(TEN))
                for n, p, r, wp in RUNNERS]
             + [("Sandals", n, p, r, ["Vegan"] if i % 2 else [], rng.choice(TEN + NO10))
                for i, (n, p, r) in enumerate(SANDALS)]
             + [("Approach shoes", n, p, r, [], rng.choice(TEN + NO10)) for n, p, r in APPROACH])
    answer = next(i for i, it in enumerate(items) if it[1] == "Ridgeline Mid WP")
    rest = [it for i, it in enumerate(items) if i != answer]
    rng.shuffle(rest)
    ordered = rest[:36] + [items[answer]] + rest[36:]
    products = [{"id": i + 1, "name": n, "brand": BRANDS[(i * 3) % len(BRANDS)], "category": c, "price": p,
                 "rating": r, "ratings": rng.randint(12, 2400), "features": f, "sizes": s}
                for i, (c, n, p, r, f, s) in enumerate(ordered)]
    out = Path(root) / "stealth-check" / "www" / "shop" / "products.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("[\n" + ",\n".join(json.dumps(x) for x in products) + "\n]\n")
    print(f"wrote {out} ({len(products)} products)")


if __name__ == "__main__":
    main(sys.argv[1])
