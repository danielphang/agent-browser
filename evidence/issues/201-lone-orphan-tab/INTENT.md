# #201 pin that pick_new_tab never adopts a lone orphan tab

**Goal.** A unit test fails if `chrome.pick_new_tab` ever adopts a new page that has no `openerId` when it is the only
new page. Such a page may be the user's own Cmd+T tab; adopting it would hand the user's tab to the agent. Today
`test_pick_none_when_ambiguous_or_foreign` checks two orphans only, so a change back to the old contract ("exactly one
new page with no `openerId` → that one") would pass every unit test.

**Smallest change.** One assertion in `abx/tests/test_cdp.py::test_pick_none_when_ambiguous_or_foreign`:
`chrome.pick_new_tab(before, before + [T("N1")], "A") is None`. No production code changes.

**Out of scope.** `chrome.py`, `cli.py` and every doc. CONTRACT.md already states the rule (#186). Other gaps in the
`pick_new_tab` tests.

**Done when / proof.**
- The new assertion passes on the branch (unit suite green).
- A mutant `pick_new_tab` that adopts a lone orphan (`r1-coder/mutant_lone_orphan.py`, loaded as a pytest plugin, no
  file in `abx/` edited) passes main's whole unit suite and fails the branch's, on the new assertion only.
- The tests diff after the tests commit is empty; the tests commit adds lines only.

**Tier.** small (one test line, no CDP method, no input or stealth behaviour, no browser behaviour).
