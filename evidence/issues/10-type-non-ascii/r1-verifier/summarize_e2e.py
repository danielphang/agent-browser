"""Summarize verifier e2e logs for #10: final values and every key/text event per field (keys.html), probe index.html."""
import json, sys
ks = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
last = max(ks, key=lambda l: l["wall"])
print("final values:", {k: v for k, v in last["vals"].items()})
print("untrusted events:", sum(not e["tr"] for e in last["ev"]), "| composition events:",
      sum(e["t"].startswith("composition") for e in last["ev"]), "| isComposing true:", sum(bool(e.get("comp")) for e in last["ev"]))
print("inputTypes:", sorted({e.get("it") for e in last["ev"] if e.get("it")}))
for e in last["ev"]:
    if e["t"] in ("keydown", "keypress", "keyup"):
        print(f"  {e['el']:3} {e['t']:9} key={e['key']!r:8} code={e['code']!r:12} kc={e.get("kc")!s:<6} which={e.get("which")!s:<6} cc={e.get("cc")!s:<6} sh={e['sh']} tr={e['tr']}")
    else:
        print(f"  {e['el']:3} {e['t']:11} it={e.get('it')!s:22} data={e.get("data")!r} tr={e['tr']}")
pr = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
pl = max((l for l in pr if l.get("page", "").endswith("index.html")), key=lambda l: l["wall"])
print("\nprobe index.html Name field (typebox) value:", repr(pl["fields"]["typebox"]))
print("probe: webdriver", {l["webdriver"] for l in pr}, "untrustedInput ever", any(l["untrustedInput"] for l in pr),
      "cdpEver", any(l["cdpEver"] for l in pr))
iev = [e for e in pl["x"]["inputEv"] if e["el"] == "typebox"]
print("probe typebox input events:", [(e["ty"], e.get("it"), e["data"], e["tr"]) for e in iev])
