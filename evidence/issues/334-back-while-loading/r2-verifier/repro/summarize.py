"""Side by side: each command's exit, seconds and first lines on main and on the branch, plus the harness reads.
Usage: python3 summarize.py <main.jsonl> <branch.jsonl> [<main2.jsonl> <branch2.jsonl> ...]"""
import json
import sys

files = sys.argv[1:]
for mf, bf in zip(files[::2], files[1::2]):
    rows = {t: [json.loads(l) for l in open(f)] for t, f in (("main", mf), ("branch", bf))}
    for t in rows:
        rows[t] = [r for r in rows[t] if "server_gets" not in r]
    flow = None
    for m, b in zip(rows["main"], rows["branch"]):
        if m.get("flow") != flow:
            flow = m.get("flow")
            print(f"\n## {flow}")
        if "argv" in m:
            print(f"- abx {' '.join(m['argv'])}")
            for t, r in (("main", m), ("branch", b)):
                url = next((l for l in r["lines"] if l.startswith(("url=", "closed tab:", "settle:"))), "")
                print(f"    {t:6}: exit {r['exit']} in {r['secs']:.1f}s  {r['line1'][:60]}  {url}")
        else:
            print(f"- harness: {m['harness']}")
            for t, r in (("main", m), ("branch", b)):
                extra = {k: r[k] for k in ("json_list_url", "page", "history", "backoff", "result") if k in r}
                if isinstance(extra.get("page"), list) and isinstance(extra["page"][0], dict):
                    extra["page"] = extra["page"][0].get("result", {}).get("value")
                print(f"    {t:6}: {json.dumps(extra)}")
