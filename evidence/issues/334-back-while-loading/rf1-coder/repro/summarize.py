"""Side by side per flow, from repro_streak.py's rows: each command's exit, seconds and url line, the page the tab shows
after the act, the host's backoff streak and the GETs the server saw for it after the streak was set.
Usage: python3 summarize.py <label>=<file.jsonl> [<label>=<file.jsonl> ...]"""
import json
import sys

trees = {}
for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    trees[label] = [r for r in map(json.loads, open(path)) if "server_gets" not in r]
width = max(map(len, trees))
flows = list(dict.fromkeys(r["flow"] for r in next(iter(trees.values()))))
for flow in flows:
    print(f"\n## {flow}")
    steps = {t: [r for r in rows if r["flow"] == flow] for t, rows in trees.items()}
    for i, first in enumerate(next(iter(steps.values()))):
        if "argv" in first:
            print(f"- abx {' '.join(first['argv'])}")
        else:
            print(f"- harness: {first['harness']}")
        for t, rows in steps.items():
            r = rows[i]
            if "argv" in r:
                url = next((l for l in r["lines"] if l.startswith(("url=", "backoff:", "HTTP"))), "")
                print(f"    {t:{width}}: exit {r['exit']} in {r['secs']:.1f}s  {r['line1'][:58]}  {url}")
            else:
                print(f"    {t:{width}}: " + json.dumps({k: r[k] for k in ("page", "backoff", "gets_since_set") if k in r}))
