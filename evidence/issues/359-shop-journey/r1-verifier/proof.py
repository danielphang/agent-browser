"""r1 verifier's own drive of the #359 shop journey, run through r1-coder/run_check.py's harness (t_abx's server and
test Chrome on the lane's ports):

    ABX_IT_CDP_PORT=9352 ABX_IT_WEB_PORT=8873 ABX_IT_BASE=$TMPDIR/abx-it-359v uv run --project abx python \
        evidence/issues/359-shop-journey/r1-coder/run_check.py . evidence/issues/359-shop-journey/r1-verifier/proof.py:proof

Prints every abx command's exit code and stdout, then the facts the Done-when names, read from the raw sources:
the server's request log (headers.jsonl), the run's actions.jsonl files and the probe rows of each shop page load.
Extra paths the committed check does not take: run B submits the search with the Search button instead of Enter;
after the product page, `abx back` twice (product -> page 2, then a pushState entry -> page 1); and Add to cart
with no size chosen (the form's `required` select must stop the GET)."""
import json
import re


def proof(t):
    def run(*a):
        r = t.abx(*a)
        print(f"$ abx {' '.join(a)}\n[exit {r.code}]\n{r.out.rstrip()}\n{('stderr: ' + r.err.strip()) if r.err.strip() else ''}")
        return r

    def count(out):
        return re.findall(r'StaticText "(\d+ results|Loading results…)"', out)

    def cards(out):
        return [n for ro, n, _, u in t.refs(out) if ro == "link" and u and "product.html" in u]

    def carts():
        return [json.loads(x)["path"] for x in t.HDRLOG.read_text().splitlines()
                if json.loads(x)["path"].startswith("/shop/cart.html")]

    facts = {}
    for name, via_button in (("A", False), ("B", True)):
        start = f"{t.BASE}/shop/index.html?tag=ver{name}"
        steps = []
        o = run("open", start)
        s = run("snapshot")
        run("type", t.ref(s.out, "searchbox", "Search") or "e0", "hiking boots")
        if via_button:
            run("click", t.ref(s.out, "button", "Search") or "e0")
        else:
            run("press", "Enter")
        s = run("snapshot"); steps.append(("search", count(s.out), s.out.splitlines()[0]))
        run("click", t.ref(s.out, "checkbox", "Waterproof") or "e0")
        s = run("snapshot"); steps.append(("waterproof", count(s.out), s.out.splitlines()[0]))
        run("click", t.ref(s.out, "button", "Show more") or "e0")
        s = run("snapshot"); steps.append(("show more", count(s.out), "Show less" in s.out))
        run("click", t.ref(s.out, "checkbox", "10") or "e0")
        s = run("snapshot"); steps.append(("size 10", count(s.out), s.out.splitlines()[0]))
        run("type", t.ref(s.out, "spinbutton", "Maximum price") or "e0", "150")
        run("click", t.ref(s.out, "button", "Go") or "e0")
        s = run("snapshot"); steps.append(("max 150", count(s.out), s.out.splitlines()[0]))
        run("select", t.ref(s.out, "combobox", "Sort by") or "e0", "Price: low to high")
        s = run("snapshot"); steps.append(("sort", count(s.out), cards(s.out)))
        run("click", t.ref(s.out, "link", "Page 2") or "e0")
        s = run("snapshot"); steps.append(("page 2", count(s.out), cards(s.out)))
        pick = run("click", t.ref(s.out, "link", "Esker Ridgeline Mid WP") or "e0")
        url = re.search(r"^url=(\S+)", pick.out, re.M)
        facts[name] = {"start": start, "steps": steps, "final_url": url and url[1], "t0": o.t0, "t1": pick.t1}
    facts["carts_after_journeys"] = carts()

    # extra path 1: Add to cart with no size chosen; the required select must stop the GET
    s = run("snapshot")
    nosize = run("click", t.ref(s.out, "button", "Add to cart") or "e0")
    facts["add_without_size"] = {"exit": nosize.code, "out": nosize.out.strip(), "carts": carts()}

    # extra path 2: back from the product page to page 2, then back through a pushState entry to page 1
    b1 = run("back")
    s1 = run("snapshot")
    b2 = run("back")
    s2 = run("snapshot")
    facts["back"] = [{"exit": b.code, "url": (re.search(r"^url=(\S+)", b.out, re.M) or [None, None])[1],
                      "header": s.out.splitlines()[0] if s.out else None, "count": count(s.out), "cards": cards(s.out)}
                     for b, s in ((b1, s1), (b2, s2))]

    # actions.jsonl rows of each journey, from the raw files
    rows = sorted((row for f in (t.HOME / "runs").glob("*/actions.jsonl") for row in map(json.loads, f.read_text()
                   .splitlines())), key=lambda row: row["ts"])
    for name in ("A", "B"):
        mine = [r for r in rows if facts[name]["t0"] <= r["ts"] <= facts[name]["t1"]]
        facts[name]["actions"] = [(r["command"], r["url"]) for r in mine]

    # probe rows: what each click actually hit, trusted changes, wheels and scrolls per shop page load
    t.wait_for(lambda: len([p for p in t.latest_per_page() if p["page"].startswith("/shop/")]) >= 5)
    facts["probe"] = [{"page": p["page"], "tag": p.get("tag"),
                       "clicked": [c.get("clicked") for c in p["x"].get("clicks", [])],
                       "changes": [(c["ty"], c["el"], c["value"], c["trusted"]) for c in p["x"].get("changes", [])
                                   if c["ty"] == "change"],
                       "wheels": p["x"].get("wheels"), "scrolls": p["x"].get("scrolls"),
                       "scrollNoWheel": p["x"].get("scrollNoWheel")}
                      for p in sorted(t.latest_per_page(), key=lambda p: p["wall"]) if p["page"].startswith("/shop/")]
    print("FACTS " + json.dumps(facts, indent=1, default=str))
