"""Main-vs-branch regression for #116 (the r1/rf1 command list): plain `text` and `text --max 50` on 9 local pages, then
`wait --text` / `wait --gone` on region.html. Usage: regress.py br|main"""
import subprocess, sys
S = "/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116r2"
w = sys.argv[1]
def ab(*a):
    r = subprocess.run([S + "/scripts/ab", w, *a], capture_output=True, text=True)
    print(r.stdout.rstrip(), flush=True)
for p in ("vt116", "region", "shadow", "frames", "roleframes", "spaces", "table", "grid", "longform"):
    ab("open", f"http://127.0.0.1:8785/{p}.html?tag=vreg"); ab("text"); ab("text", "--max", "50")
ab("open", "http://127.0.0.1:8785/region.html?tag=vreg")
ab("wait", "--text", "7:05 AM Front nine", "--timeout", "3")
ab("wait", "--text", "Sold-out tee time", "--timeout", "2")
ab("wait", "--gone", "Sold-out tee time", "--timeout", "2")
