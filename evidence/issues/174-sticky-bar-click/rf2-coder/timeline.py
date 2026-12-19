"""Per tag, from a repro run's probe.jsonl: the last probe row's wheel count, last wheel time, scroll-without-wheel
times and mousedown times (all page-relative ms, per document). Usage: python3 timeline.py <probe.jsonl> <tag>..."""
import json, sys
rows = [json.loads(l) for l in open(sys.argv[1]) if l.strip().startswith("{")]
for tag in sys.argv[2:]:
    mine = [r for r in rows if r.get("tag") == tag]
    if not mine:
        print(tag, "no rows"); continue
    r = max(mine, key=lambda x: x["wall"]); x = r["x"]
    print(f"{tag}: wall={r['wall']} scrollY={r.get('scrollY')} wheels={x.get('wheels')} lastWheel={x.get('lastWheel')} "
          f"scrollNoWheel={x.get('scrollNoWheel')} noWheel_t={[n['t'] for n in x.get('noWheelLog', [])]} "
          f"mousedown_t={[(c['el'], c.get('t')) for c in x.get('clicks', [])]}")
