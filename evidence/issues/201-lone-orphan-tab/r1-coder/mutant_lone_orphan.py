"""pytest plugin: replaces chrome.pick_new_tab with one that also adopts a lone orphan page (no openerId).

MUTANT=old-contract: the pre-#186 CONTRACT.md wording, read literally; our own tab counts as an orphan when it is not
in `before` (a first command, whose `seen` list is empty).
MUTANT=other-tab: the same, minus our own tab; only a page that is not current_target_id is adopted.

Run from abx/: MUTANT=<variant> PYTHONPATH=<this folder> uv run pytest -q -p mutant_lone_orphan
"""
import os

from abx import chrome

SKIP_SELF = {"old-contract": False, "other-tab": True}[os.environ["MUTANT"]]


def adopts_lone_orphan(before, after, current_target_id):
    known = {t["targetId"] for t in before}
    new = [t for t in after if t["type"] == "page" and t["targetId"] not in known]
    if mine := next((t["targetId"] for t in new if t.get("openerId") == current_target_id), None):
        return mine
    orphans = [t["targetId"] for t in new
               if "openerId" not in t and not (SKIP_SELF and t["targetId"] == current_target_id)]
    return orphans[0] if len(orphans) == 1 else None


chrome.pick_new_tab = adopts_lone_orphan
