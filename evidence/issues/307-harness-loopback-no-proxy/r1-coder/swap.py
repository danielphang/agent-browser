"""#307 lever: route t_abx.py's loopback calls past any proxy. Run on main's stealth-check/t_abx.py; prints the counts."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text()
n_open = s.count("urllib.request.urlopen(")
s = s.replace("urllib.request.urlopen(", "DIRECT.open(")
# continuation lines aligned under the old open paren move left by the length difference
s = s.replace('json/list",\n' + " " * 69 + "timeout=5)", 'json/list",\n' + " " * 57 + "timeout=5)")
s = s.replace('json/list",\n' + " " * 73 + "timeout=5)", 'json/list",\n' + " " * 61 + "timeout=5)")
s = s.replace('method="PUT"),\n' + " " * 27 + "timeout=5)", 'method="PUT"),\n' + " " * 16 + "timeout=5)")
n_ws = s.count("max_size=None) as c:")
s = s.replace("max_size=None) as c:", "max_size=None, proxy=None) as c:")
anchor = 'BASE = f"http://127.0.0.1:{WEB_PORT}"\n'
assert s.count(anchor) == 1
s = s.replace(anchor, anchor + "DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))\n")
doc = "- Kills the Chrome it caused (matched by the throwaway profile path) and the server on exit.\n"
assert s.count(doc) == 1
s = s.replace(doc, doc + "- Talks to the test Chrome (`/json/*` and its websockets) and the probe server directly, never through a proxy (#307).\n")
p.write_text(s)
print(f"urlopen -> DIRECT.open: {n_open}; connect(..., proxy=None): {n_ws}")
