"""#170: main vs branch side by side from repro-main.jsonl and repro-branch.jsonl (repro.py's output).
Usage: python3 compare.py > repro-compare.txt   (run in this folder)"""
import json

WANT = {"Search box": "San Francisco golf courses near me", "Reply": "tee times at baylands golf course today",
        "Message": "Hello there again", "Count": "12345670", "City": "San Jose CA"}
print("#170 repro, main (93da2a6) vs branch, same commands via the real CLI on fields.html (repro.py)")
print("source: repro-main.jsonl, repro-branch.jsonl; transcripts: repro-*.transcript.txt\n")
for tree in ("main", "branch"):
    print(f"== {tree}")
    for r in map(json.loads, open(f"repro-{tree}.jsonl")):
        if r["scenario"] == "append":
            print(f"  append run {r['run']}: type exits={list(r['type_exits'].values())}")
            for name, want in WANT.items():
                print(f"    {name:10} {'OK ' if r['values'][name] == want else 'BAD'} {r['values'][name]!r}")
        elif r["scenario"].startswith("type twice"):
            print(f"  'hello' then ' world' into Empty box: {'OK ' if r['value'] == 'hello world' else 'BAD'} "
                  f"{r['value']!r}")
        elif r["scenario"].startswith("newline"):
            ok = r["value"] == "line one line two end line four"
            print(f"  Notes recipe run {r['run']} (type ' end', press Enter, type 'line four'): {'OK ' if ok else 'BAD'} "
                  f"{r['value']!r} (snapshot collapses the newlines)")
        else:
            print(f"  --clear, page-measured: holds={r['holds_ms']} gaps={r['gaps_ms']} value={r['value']!r}")
