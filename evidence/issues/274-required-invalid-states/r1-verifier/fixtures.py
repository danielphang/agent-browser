"""Print format_snapshot of every captured AX fixture in abx/tests with whichever abx is importable."""
import glob, json, sys
from abx import page
for f in sorted(glob.glob(sys.argv[1] + "/ax_*.json")):
    d = json.load(open(f))
    nodes = d["nodes"] if isinstance(d, dict) and "nodes" in d else d
    print("=====", f.rsplit("/", 1)[1])
    print(page.format_snapshot(nodes, "http://x/", "T", max_chars=10**9))
