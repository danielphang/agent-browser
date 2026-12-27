"""Counts the page questions one `abx type e7 " yo"` asks, with the fake page of the tree's abx/tests/test_type.py.
Run from a tree: TREE=<tree> uv run --project <tree>/abx pytest <this file> -q -s -p no:cacheprovider"""
import os
import sys

sys.path.insert(0, os.path.join(os.environ["TREE"], "abx", "tests"))
import test_type as t  # noqa: E402
from abx import page  # noqa: E402

CHIP = getattr(page, "CHIP_CARET_JS", None)


def report(name, cdp):
    calls = [p.get("functionDeclaration") for m, p in cdp.sent if m == "Runtime.callFunctionOn"]
    resolves = sum(m == "DOM.resolveNode" for m, _ in cdp.sent)
    print(f"{name}: CHIP_CARET_JS calls={calls.count(CHIP) if CHIP else 0}, all Runtime.callFunctionOn={len(calls)}, "
          f"DOM.resolveNode={resolves}, keys={''.join(p.get('text', '') for p in t.keys(cdp))!r}")


def test_count(monkeypatch, tmp_path):
    print(f"\ntree {os.environ['TREE']}: page.CHIP_CARET_JS defined={CHIP is not None}")
    cdp = t.FakeCDP()
    t.run_type(monkeypatch, tmp_path, cdp, " yo")
    report("caret in editable text (input, textarea or editor)", cdp)
    if CHIP:
        cdp = t.ChipCDP(inserts=True)
        t.run_type(monkeypatch, tmp_path, cdp, " yo")
        report("caret in a contenteditable=false part, page inserts the keys", cdp)
