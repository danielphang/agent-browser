"""Print format_snapshot (default mode) of an AX capture with a given page.py. usage: render.py <page.py> <capture.json>"""
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("p", sys.argv[1]); m = importlib.util.module_from_spec(spec)
m.__package__ = "abx"; spec.loader.exec_module(m)
print(m.format_snapshot(json.load(open(sys.argv[2])), "u", "t", max_chars=10**9))
