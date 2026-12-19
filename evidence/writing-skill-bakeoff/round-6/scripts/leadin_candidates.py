"""List every lead-in candidate leadins.py (version 2) sees in the round-6 drafts, with arm names hidden, for a hand check.
Usage: leadin_candidates.py ROUND_DIR list     writes results/leadin-candidates.json: the distinct candidate sentences in a
                                               shuffled order, each with its count. No arm, cell, file or pattern verdict.
       leadin_candidates.py ROUND_DIR compare  reads results/leadin-hand-labels.json ({sentence: label}) and compares the
                                               hand labels with the pattern; adds the pattern verdict and writes the file back.
A candidate is a prose sentence that ends its line with a colon before a list, table, code block, quote or new paragraph
(colon_leadins), or a sentence the no-colon pattern matches. Hand labels: "counting", "pointing", "empty" or
"announce" (all four are scaffolding lead-ins), or "no"."""
import sys, os, re, json, random, importlib.util
R, mode = sys.argv[1], sys.argv[2]; here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("leadins", f"{here}/leadins.py"); L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
cand = {}
for cell in sorted(os.listdir(f"{R}/drafts")):
    for f in sorted(os.listdir(f"{R}/drafts/{cell}")):
        for pid, body in L.sections(open(f"{R}/drafts/{cell}/{f}").read()).items():
            r = L.scan(body)
            for x in r["colon_leadins"]:
                d = cand.setdefault(x, {"n": 0, "pat": 0, "colon": True}); d["n"] += 1
            for x in r["scaffold"]:
                d = cand.setdefault(x, {"n": 0, "pat": 0, "colon": False}); d["pat"] += 1
                if x not in r["colon_leadins"]: d["n"] += 1
if mode == "list":
    keys = sorted(cand); random.Random("round-6-leadins").shuffle(keys)
    json.dump({k: {"occurrences": cand[k]["n"]} for k in keys}, open(f"{R}/results/leadin-candidates.json", "w"), indent=1, ensure_ascii=False)
    print(len(keys), "distinct candidates,", sum(c["n"] for c in cand.values()), "occurrences")
else:
    hand = json.load(open(f"{R}/results/leadin-hand-labels.json")); hand = {k: (v["hand"] if isinstance(v, dict) else v) for k, v in hand.items()}
    assert set(hand) == set(cand), (set(hand) ^ set(cand))
    out, agree, miss, extra = {}, 0, [], []
    for k in sorted(cand):
        pat = cand[k]["pat"] > 0; h = hand[k] != "no"; out[k] = {"hand": hand[k], "pattern": pat, "occurrences": cand[k]["n"], "colon": cand[k]["colon"]}
        if pat == h: agree += 1
        elif h: miss.append(k)
        else: extra.append(k)
    json.dump(out, open(f"{R}/results/leadin-hand-labels.json", "w"), indent=1, ensure_ascii=False)
    print(f"{len(cand)} distinct candidates; pattern agrees with the hand label on {agree}")
    print("hand says lead-in, pattern misses:", miss); print("pattern counts, hand says no:", extra)
    print("hand lead-ins:", sum(v["occurrences"] for v in out.values() if v["hand"] != "no"), "occurrences; pattern:", sum(c["pat"] for c in cand.values()))
