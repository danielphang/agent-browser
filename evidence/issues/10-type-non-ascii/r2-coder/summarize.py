"""Summarize keys.html log for r2: final values (repr, so U+3000/NBSP are visible) and the key events of the space chars."""
import json, sys
ks = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
last = max(ks, key=lambda l: l["wall"])
print("final values:", {k: repr(v) for k, v in last["vals"].items()})
ev = last["ev"]
print("untrusted:", sum(not e["tr"] for e in ev), "| composition:", sum(e["t"].startswith("composition") for e in ev),
      "| inputTypes:", sorted({e.get("it") for e in ev if e.get("it")}))
for e in ev:
    if (e.get("key") or e.get("data") or "") in ("　", " ", " "):
        print(f"  {e['el']:3} {e['t']:11} key={e.get('key')!r} code={e.get('code')!r} kc={e.get('kc')} cc={e.get('cc')} it={e.get('it')} data={e.get('data')!r} tr={e['tr']}")
