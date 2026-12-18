"""Re-count the coder's '541 of 904 saved t_abx transcripts' claim: transcripts with an `abx open .../frames.html?tag=frames`,
and how many print url=...frame.html (the iframe's url) for it. Also de-duplicated by file content (worktrees share evidence)."""
import hashlib, re, sys
from pathlib import Path
roots = [Path(p) for p in sys.argv[1:]]
files = [f for r in roots for f in r.rglob("transcript.txt")]
tot = bad = 0; seen = {}
for f in files:
    t = f.read_text(errors="replace")
    i = t.find("frames.html?tag=frames")
    if i < 0 or "$ abx open" not in t[max(0, t.rfind("\n", 0, i) - 200):i + 40]:
        continue
    seg = t[i:i + 600]
    m = re.search(r"url=(\S+)", seg)
    wrong = bool(m and "/frame.html" in m.group(1))
    tot += 1; bad += wrong
    seen[hashlib.sha1(t.encode()).hexdigest()] = wrong
print(f"files={len(files)} with frames open={tot} wrong url={bad}")
print(f"unique by content: {len(seen)} wrong={sum(seen.values())}")
