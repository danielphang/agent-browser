"""#311 r1 verifier: from a keylog-<label>.jsonl the v311 page POSTed (every keydown/keyup it got, isTrusted and
timeStamp), print each key's dwell (down->up) and the flight before it (previous up -> this down), grouped by
ArrowRight vs other keys, and whether every event was trusted. usage: keygaps.py <keylog.jsonl>"""
import json, statistics, sys

evs = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
evs.sort(key=lambda e: e["ts"])
print("events:", len(evs), "untrusted:", sum(not e["trusted"] for e in evs))
keys = {}
dwell, flight = {"ArrowRight": [], "other": []}, {"ArrowRight": [], "after ArrowRight": [], "other": []}
prev_up, prev_key = None, None
for e in evs:
    g = "ArrowRight" if e["key"] == "ArrowRight" else "other"
    if e["type"] == "keydown":
        keys[e["key"]] = e["ts"]
        if prev_up is not None and e["ts"] - prev_up < 3000:  # same `type` command
            flight["after ArrowRight" if prev_key == "ArrowRight" else g].append(e["ts"] - prev_up)
    elif e["key"] in keys:
        dwell[g].append(e["ts"] - keys.pop(e["key"]))
        prev_up, prev_key = e["ts"], e["key"]
for name, d in (("dwell", dwell), ("flight", flight)):
    for g, xs in d.items():
        if xs:
            print(f"{name:6} {g:17} n={len(xs):3} min={min(xs):6.1f} median={statistics.median(xs):6.1f} max={max(xs):7.1f} ms")
