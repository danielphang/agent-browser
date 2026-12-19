"""pytest plugin: replaces chrome.pick_new_tab with a rewrite that keeps the CONTRACT.md behaviour (opener match only)
but changes every internal (loop instead of generator, no `known` set). The new assertion must still pass.
Run from abx/: PYTHONPATH=<this folder> uv run pytest -q -p refactor_pick tests/test_cdp.py -k pick"""
from abx import chrome


def rewritten(before, after, current_target_id):
    for t in after:
        if t["type"] != "page" or t.get("openerId") != current_target_id:
            continue
        if all(b["targetId"] != t["targetId"] for b in before):
            return t["targetId"]
    return None


chrome.pick_new_tab = rewritten
