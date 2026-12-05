"""Last probe report per trial tag: where mousedown/click landed (empty list = no press reached the page)."""
import json, sys
last = {}
for line in open(sys.argv[1]):
    if line.strip().startswith("{"):
        d = json.loads(line); last[d.get("tag")] = d
for tag, d in last.items():
    print(tag, "inputs=", d.get("inputs"), "clicks=", (d.get("x") or {}).get("clicks"), "webdriver=", d.get("webdriver"),
          "cdpEver=", d.get("cdpEver"), "untrusted=", d.get("untrustedInput"))
