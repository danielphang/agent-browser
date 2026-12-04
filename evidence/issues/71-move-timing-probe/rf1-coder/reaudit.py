"""Re-judge every abx click of the r1-verifier integration run with the fixed movestats (approach after last pause)."""
import json, sys
sys.path.insert(0, "stealth-check")
import movestats
seen = set()
for line in open(sys.argv[1]):
    l = json.loads(line)
    for c in (l.get("x") or {}).get("clicks", []):
        if (l["page"], c["el"], c["t"], c.get("wall")) in seen or c.get("hold") is None:
            continue  # the probe re-posts its whole log on every event; judge each finished click once
        seen.add((l["page"], c["el"], c["t"], c.get("wall")))
        p = c.get("path") or []
        s = movestats.path_stats(p)
        print(l["page"].rsplit("/", 1)[-1], l.get("tag"), c["el"], f"raw_n={len(p)} approach_n={s['n']}",
              {k: round(v, 3) for k, v in s.items() if k != "n"}, movestats.path_problems(s))
