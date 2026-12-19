"""Summarize local-proof-probe.jsonl: final field value, keydowns and text-input events on #typebox (issue #10)."""
import json, sys
ls = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
last = max((l for l in ls if l.get("page", "").endswith("index.html")), key=lambda l: l["wall"])
print("final typebox value:", repr(last["fields"]["typebox"]))
print("probe: webdriver", {l["webdriver"] for l in ls}, "untrustedInput ever", any(l["untrustedInput"] for l in ls),
      "cdpEver", any(l["cdpEver"] for l in ls))
print("-- keydown/keyup on typebox (key, code, keyCode, shift)")
for k in last["x"]["keys"]:
    if k["el"] == "typebox":
        print(f"  {k['ty']} {k['key']!r:10} {k['code']!r:12} {k['kc']:4} sh={k['sh']} meta={k['meta']}")
print("-- text-input events on typebox (type, inputType, data, isTrusted)")
for e in last["x"]["inputEv"]:
    if e["el"] == "typebox":
        print(f"  {e['ty']:12} {e['it']!s:22} {e['data']!r:6} trusted={e['tr']}")
ev = [e for e in last["x"]["inputEv"] if e["el"] == "typebox"]
print("composition events:", sum(e["ty"].startswith("composition") for e in ev),
      "| untrusted:", sum(not e["tr"] for e in ev),
      "| inputTypes:", sorted({e["it"] for e in ev if e["it"]}))
