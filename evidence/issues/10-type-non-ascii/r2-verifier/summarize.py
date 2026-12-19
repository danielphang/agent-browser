"""Summarize verifier r2 e2e logs: final field values, trust/composition counts, key events per char, probe Name field."""
import json, sys
ks = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
last = max(ks, key=lambda l: l["wall"]); ev = last["ev"]
print("keys.html final values:", {k: ascii(v) for k, v in last["vals"].items()})
print("untrusted:", sum(not e["tr"] for e in ev), "| composition:", sum(e["t"].startswith("composition") for e in ev),
      "| isComposing:", sum(bool(e.get("comp")) for e in ev), "| inputTypes:", sorted({e["it"] for e in ev if e.get("it")}))
for f in ("inp", "ta", "ce"):
    kd = [e for e in ev if e["el"] == f and e["t"] == "keydown" and e["key"] not in ("Shift", "Meta", "Backspace", "a")]
    ins = [e for e in ev if e["el"] == f and e["t"] == "input"]
    print(f"{f}: char keydowns={len(kd)} input events={len(ins)}")
for e in ev:
    if e["t"] in ("keydown", "keypress", "keyup"):
        print(f"  {e['el']:3} {e['t']:9} key={ascii(e['key']):14} code={e['code']!r:10} kc={e['kc']!s:<6} cc={e['cc']!s:<6} sh={e['sh']} tr={e['tr']}")
    else:
        print(f"  {e['el']:3} {e['t']:11} it={e.get('it')!s:20} data={ascii(e.get('data'))} tr={e['tr']}")
pr = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
pl = max((l for l in pr if l.get("page", "").endswith("index.html")), key=lambda l: l["wall"])
print("\nprobe index.html Name field (typebox) value:", repr(pl["fields"]["typebox"]), "== 'José Ñoño 東京':", pl["fields"]["typebox"] == "José Ñoño 東京")
print("probe: webdriver", {l["webdriver"] for l in pr}, "untrustedInput ever", any(l["untrustedInput"] for l in pr), "cdpEver", any(l["cdpEver"] for l in pr))
iev = [e for e in pl["x"]["inputEv"] if e["el"] == "typebox"]
print("probe typebox input events:", [(e["ty"], e.get("it"), e["data"], e["tr"]) for e in iev])
print("probe typebox composition events:", [e for e in pl["x"]["inputEv"] if "comp" in str(e.get("ty"))])
