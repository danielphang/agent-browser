"""Summarise probe rows from edgeprobe.html (tag v283): per page load, the last row's detection fields and clicks."""
import json, sys
rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
last = {}
for r in rows:
    last[r["pid"]] = r
flags = ["webdriver", "cdpNow", "cdpEver", "legacyEver", "untrustedInput", "inputHidden", "inputUnfocused"]
for pid, r in last.items():
    x = r.get("x", {})
    print(pid, {f: r.get(f) for f in flags}, "b3.foreign=", (r.get("b3") or {}).get("foreign"), "globals=", r.get("globals"),
          "fields=", r.get("fields"), "clicks=", [(c["el"], c["moves"], c["hold"], c["clicked"]) for c in x.get("clicks", [])],
          "keys=", len(x.get("keys", [])), "progFocus=", x.get("progFocus"))
bad = [pid for pid, r in last.items() if any(r.get(f) for f in flags[:5]) or (r.get("b3") or {}).get("foreign")
       or r.get("globals") or (r.get("x") or {}).get("progFocus")]
print("page loads:", len(last), "with any detection flag set:", bad)
