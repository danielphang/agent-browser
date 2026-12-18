"""Rewrite pick_new_tab in <root>/abx/abx/chrome.py so it adopts a lone orphan page.
m1: old CONTRACT wording read literally ("else, if exactly one new page has no openerId, that one").
m2: same, but never our own tab (the user's Cmd+T case)."""
import sys, pathlib
root, variant = sys.argv[1], sys.argv[2]
p = pathlib.Path(root, "abx/abx/chrome.py")
src = p.read_text()
old = '''    known = {t["targetId"] for t in before}
    return next((t["targetId"] for t in after if t["type"] == "page" and t["targetId"] not in known
                 and t.get("openerId") == current_target_id), None)
'''
assert src.count(old) == 1, "pick_new_tab body not found"
skip = "and t['targetId'] != current_target_id" if variant == "m2" else ""
new = f'''    known = {{t["targetId"] for t in before}}
    fresh = [t for t in after if t["type"] == "page" and t["targetId"] not in known]
    mine = next((t["targetId"] for t in fresh if t.get("openerId") == current_target_id), None)
    if mine:
        return mine
    orphans = [t["targetId"] for t in fresh if "openerId" not in t {skip}]
    return orphans[0] if len(orphans) == 1 else None
'''
p.write_text(src.replace(old, new))
print(f"mutated {p} ({variant})")
