"""Removed-node reproduction for #116 text <ref>: fresh load of vt116.html, snapshot, remove a region (one the page
keeps a reference to, one it drops), then `text` of the region's ref and of a button inside it; `click` of that button
as the control (click checks isConnected, #349). Repeated after a 5 s pause. Usage: removed.py br|main <run-no>"""
import re, subprocess, sys, time
S = "/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116"
w, n = sys.argv[1], sys.argv[2]
def ab(*a):
    r = subprocess.run([S + "/scripts/ab", w, *a], capture_output=True, text=True)
    print(r.stdout.rstrip(), flush=True)
    return r.stdout
def ref(out, role, name):
    m = re.search(rf'- {role} "{re.escape(name)}".*\[(e\d+)\]', out)
    return m and m.group(1)
ab("open", f"http://127.0.0.1:8785/vt116.html?run={n}")
s = ab("snapshot", "--all")
for region, button, remove in (("Kept list", "Kept row two", "Remove kept"), ("Dropped list", "Dropped row two", "Remove dropped")):
    rr, rb = ref(s, "region", region), ref(s, "button", button)
    ab("text", rr); ab("click", ref(s, "button", remove))
    ab("text", rr); ab("text", rb)
    time.sleep(5)
    ab("text", rr); ab("text", rb); ab("click", rb)
