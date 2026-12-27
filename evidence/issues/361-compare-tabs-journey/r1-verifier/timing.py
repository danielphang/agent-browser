"""Per journey transcript: each `wait --text 'per night'` and the click before it, with exit and seconds, and the
`new tab:` line that click printed. Usage: python3 timing.py <transcript>..."""
import re, sys
for path in sys.argv[1:]:
    blocks = re.split(r"^\$ abx ", open(path).read(), flags=re.M)[1:]
    rows, last_click = [], None
    for b in blocks:
        cmd, meta = b.split("\n", 2)[:2]
        m = re.match(r"\[exit (-?\d+)\] \[([\d.]+)s\]", meta)
        if cmd.startswith("click"):
            nt = re.search(r"^new tab: (\S+)", b, re.M)
            last_click = (cmd, m[1], m[2], nt and nt[1])
        if cmd.startswith("wait --text 'per night'"):
            rows.append((last_click, (m[1], m[2])))
    print(f"== {path}: {len(blocks)} commands; {len(rows)} waits")
    for (cmd, ce, cs, nt), (we, ws) in rows:
        print(f"  {cmd} -> exit {ce} {cs}s new tab: {nt} | wait exit {we} {ws}s")
