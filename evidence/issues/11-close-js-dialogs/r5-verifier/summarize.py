# Summarise probe logs: per-page line counts, tell hits, distinct /dialog.html field values.
import json, sys, collections
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f) if l.strip()]
    pages = collections.Counter(r.get("page") for r in rows)
    tells = collections.Counter()
    for r in rows:
        for k in ("cdpNow", "cdpEver", "untrustedInput"):
            if r.get(k): tells[k] += 1
        if r.get("webdriver"): tells["webdriver"] += 1
        for k in ("inputHidden", "inputUnfocused"):
            if r.get(k): tells[k] += 1
    print(f"== {f} probe lines: {len(rows)} {dict(pages)} tell hits: {dict(tells)}")
    print("# distinct /dialog.html field values (answers as the page recorded them):")
    seen = []
    for r in rows:
        if r.get("page") == "/dialog.html" and r.get("fields") not in seen:
            seen.append(r.get("fields")); print("  " + json.dumps(r["fields"]))
