"""#116 Done-when on local pages, one abx (br or main): region.html's Results region and its shadow line's StaticText,
--max on the region, hidden region, reload -> stale; frames.html same-origin and cross-site frame refs; plain text of
region.html for comparison. Usage: proof.py br|main"""
import re, subprocess, sys
S = "/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v116r2"
w = sys.argv[1]
def ab(*a):
    r = subprocess.run([S + "/scripts/ab", w, *a], capture_output=True, text=True)
    print(r.stdout.rstrip(), flush=True)
    return r.stdout
def ref(out, role, name):
    m = re.search(rf'- {role} "{re.escape(name)}".*\[((?:f\d+)?e\d+)\]', out)
    return m and m.group(1)
url = "http://127.0.0.1:8785/region.html?tag=vproof"
ab("open", url); s = ab("snapshot", "--all")
region, slot = ref(s, "region", "Results"), ref(s, "StaticText", "7:05 AM Front nine")
ab("text"); ab("text", region); ab("text", slot); ab("text", region, "--max", "10")
ab("click", ref(s, "button", "Hide results")); ab("text", region)
ab("open", url); ab("text", region)
ab("open", "http://127.0.0.1:8785/frames.html?tag=vproof"); s = ab("snapshot")
ab("text", ref(s, "button", "same frame button")); ab("text", ref(s, "button", "cross frame button"))
