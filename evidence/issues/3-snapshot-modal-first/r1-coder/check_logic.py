"""Apply the t_abx.py 'open dialog listed first' condition to the real snapshot outputs in local-proof.txt
(before = main, after = this branch). Expect before False, after True."""
import re, sys
txt = open(sys.argv[1]).read()
REF = re.compile(r'^\s*- (\S+) "(.*)" \[(e\d+)\](?: -> (\S+))?\s*$')
def ref(out, role, name):
    return next((m.group(3) for m in (REF.match(l) for l in out.splitlines()) if m and m.group(1, 2) == (role, name)), None)
for label in ["BEFORE", "AFTER (worktree"]:
    blk = txt.split(f"=== {label}")[1].split("\n$ ", 1)[1].split("[exit")[0]
    out = blk.split("\n", 1)[1]  # drop the command line
    dl = out.splitlines()
    first = REF.match(dl[2]) if len(dl) > 2 else None
    ok = (first is not None and first.group(1) == "dialog" and ref(out, "button", "Close modal") is not None
          and "rest of the page is behind" in out and "truncated" in dl[-1] and "Closed dialog button" not in out)
    print(f"{label.split()[0]}: check={ok} line2={dl[2]!r} close={ref(out, 'button', 'Close modal')} last={dl[-1]!r}")
