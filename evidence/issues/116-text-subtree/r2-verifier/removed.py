"""V1 re-check for #116 `text <ref>` of a removed element (same steps as r1-verifier/removed.py): a fresh load of
vt116.html, `snapshot --all`, then per region (one the page keeps in a variable, one it drops): `text` of the region,
Remove, `text` of the region and of a button inside it, a 5 s pause, both again, and `click` of that button as the
control (click checks isConnected, #349). Then region.html: `text` of the Results region and of its shadow line's
StaticText, Remove results (the page keeps the region in a variable), both again, then plain `text` and
`wait --text` of a line still on the page (the document exemption). Usage: removed.py br|main <run-no>"""
import re, subprocess, sys, time
S = "/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116r2"
w, n = sys.argv[1], sys.argv[2]
def ab(*a):
    r = subprocess.run([S + "/scripts/ab", w, *a], capture_output=True, text=True)
    print(r.stdout.rstrip(), flush=True)
    return r.stdout
def ref(out, role, name):
    m = re.search(rf'- {role} "{re.escape(name)}".*\[(e\d+)\]', out)
    return m and m.group(1)
print(f"##### run {n} [{w}]", flush=True)
ab("open", f"http://127.0.0.1:8785/vt116.html?run={n}")
s = ab("snapshot", "--all")
for region, button, remove in (("Kept list", "Kept row two", "Remove kept"), ("Dropped list", "Dropped row two", "Remove dropped")):
    rr, rb = ref(s, "region", region), ref(s, "button", button)
    ab("text", rr); ab("click", ref(s, "button", remove))
    ab("text", rr); ab("text", rb)
    time.sleep(5)
    ab("text", rr); ab("text", rb); ab("click", rb)
ab("open", f"http://127.0.0.1:8785/region.html?run={n}")
s = ab("snapshot", "--all")
rr, rs = ref(s, "region", "Results"), ref(s, "StaticText", "7:05 AM Front nine")
ab("text", rr); ab("text", rs)
ab("click", ref(s, "button", "Remove results"))
ab("text", rr); ab("text", rs)
ab("text"); ab("wait", "--text", "Greens aeration on Monday.", "--timeout", "3")
