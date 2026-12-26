"""For each `wait --url sort=price` in an integration run: when the harness spawned it (t_abx.py's t0, which check
288's new gate compares with the push), when abx's main() began (the action log's ts), and when it ended, each in ms
after the page's logged click and relative to its logged pushState (the `text` that follows the wait prints both).

Usage: python3 url_start.py <run transcript.txt> <run home/runs/<date>/actions.jsonl>"""
import json
import re
import sys

transcript, actions = sys.argv[1:3]
entries = re.findall(r"^\$ abx ([^\n]*)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]\n--- stdout\n(.*?)--- stderr",
                     open(transcript).read(), re.M | re.S)
rows = [r for r in map(json.loads, open(actions)) if r["command"] == "wait" and r["args"].get("url") == "sort=price"]
waits = [i for i, e in enumerate(entries) if e[0] == "wait --url sort=price"]
for n, i in enumerate(waits):
    after = next(e for e in entries[i + 1:] if e[0] == "text")[4]
    click, push = (int(re.search(rf"{w} at (\d+)", after)[1]) for w in ("sort clicked", "url changed"))
    spawn, secs = float(entries[i][3]) * 1000, float(entries[i][2]) * 1000
    main = rows[n]["ts"] * 1000
    print(json.dumps({"wait": n, "push_after_click": push - click,
                      "spawn_after_click": round(spawn - click), "abx_main_after_click": round(main - click),
                      "spawn_minus_push": round(spawn - push), "abx_main_minus_push": round(main - push),
                      "end_minus_push": round(spawn + secs - push), "abx_main_minus_spawn": round(main - spawn)}))
