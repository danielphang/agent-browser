"""V1 reproduction for #116 `text <ref>` of a removed element (after the r1 verifier's removed.py): a fresh load of
vt116.html, `snapshot --all`, then per region (one the page keeps a reference to, one it drops): `text` of the region,
Remove, `text` of the region and of a button inside it, a 5 s pause, both again, and `click` of that button as the
control (click checks isConnected, #349). Usage: removed.py <web port> <run-no>"""
import re, subprocess, sys, time
AB = sys.argv[0].rsplit("/", 1)[0] + "/ab"
port, n = sys.argv[1], sys.argv[2]
def ab(*a):
    r = subprocess.run([AB, *a], capture_output=True, text=True)
    print(r.stdout.rstrip(), flush=True)
    return r.stdout
def ref(out, role, name):
    m = re.search(rf'- {role} "{re.escape(name)}".*\[(e\d+)\]', out)
    return m and m.group(1)
ab("open", f"http://127.0.0.1:{port}/vt116.html?run={n}")
s = ab("snapshot", "--all")
for region, button, remove in (("Kept list", "Kept row two", "Remove kept"), ("Dropped list", "Dropped row two", "Remove dropped")):
    rr, rb = ref(s, "region", region), ref(s, "button", button)
    ab("text", rr); ab("click", ref(s, "button", remove))
    ab("text", rr); ab("text", rb)
    time.sleep(5)
    ab("text", rr); ab("text", rb); ab("click", rb)
