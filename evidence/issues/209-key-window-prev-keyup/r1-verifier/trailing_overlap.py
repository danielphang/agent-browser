"""#209 r1 verifier: the mirror case the fix leaves open. The branch's in_window still ends 300 ms after a command's t1,
so the NEXT command's first events can be counted toward this command when a check reads this command's window after
the next one ran. Over every recorded t_abx.py run still on disk, list the keys and clicks the branch harness counts
toward command i that came at or after command i+1's t0.

Usage, from the worktree root:
  uv run --project abx python trailing_overlap.py <branch t_abx.py> -- <run output .txt>..."""
import importlib.util
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

CMD = re.compile(r"^\$ abx (.*)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]", re.M)

split = sys.argv.index("--")
os.environ["ABX_IT_BASE"] = tempfile.mkdtemp(prefix="overlap-")
path = sys.argv[1]
outputs = sys.argv[split + 1:]
sys.argv = [path]
spec = importlib.util.spec_from_file_location("t_abx_branch", path)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
read_pages = b.latest_per_page

seen, rows, windows = set(), [], 0
for out in outputs:
    m = re.search(r"^run dir: (\S+)", Path(out).read_text(errors="replace"), re.M)
    run = Path(m.group(1)) if m else None
    if not run or run in seen or not (run / "probe.jsonl").exists() or not (run / "transcript.txt").exists():
        continue
    seen.add(run)
    cmds = [b.R(tuple(a.split(" ")), int(c), "", "", float(t0), float(t0) + float(s))
            for a, c, s, t0 in CMD.findall((run / "transcript.txt").read_text(errors="replace"))]
    b.LOG = run / "probe.jsonl"
    pages = read_pages()
    b.latest_per_page = lambda p=pages: p
    for r, nxt in zip(cmds, cmds[1:]):
        windows += 1
        for kind, fn in (("key", b.keys_in), ("click", b.clicks_in)):
            for e in fn(r):
                if e["wall"] >= nxt.t0 * 1000:
                    rows.append((run.name, " ".join(r.argv)[:30], " ".join(nxt.argv)[:30], kind, e.get("el"),
                                 e.get("ty", ""), round(e["wall"] - nxt.t0 * 1000)))
print(f"runs: {len(seen)}; command windows with a next command: {windows}")
print(f"events the branch counts toward command i that came at/after command i+1's t0: {len(rows)}")
print(f"{'run':22} {'command i':30} {'command i+1':30} {'kind':5} {'el':12} ty ms_after_next_t0")
for row in rows:
    print(f"{row[0]:22} {row[1]:30} {row[2]:30} {row[3]:5} {str(row[4])[:12]:12} {row[5]:2} {row[6]}")
print("\nby command i (first word):", dict(Counter(r[1].split(" ")[0] for r in rows)))
