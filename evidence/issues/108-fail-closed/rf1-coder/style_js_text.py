"""Run abx's STYLE_JS in node with `this` = a stand-in Text node (nodeType 3, no getBoundingClientRect), as Chrome does
for a StaticText ref's backend node, and print what it returns or throws."""
import json, subprocess, sys
sys.path.insert(0, "abx")
from abx.page import STYLE_JS
js = f"const f = ({STYLE_JS}); try {{ console.log('returned ' + JSON.stringify(f.call({{nodeType: 3, isConnected: true, parentElement: null}}))); }} catch (e) {{ console.log('threw ' + e); }}"
r = subprocess.run(["node", "-e", js], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
