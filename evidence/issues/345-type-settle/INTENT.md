# #345 `type` can wait for the page to settle, so the next snapshot shows the suggestions

**Goal.** An agent types "San F" into a "Where to?" box and takes a snapshot at once. The page shows its suggestion
list about 900 ms after the last key (a debounce, then a fetch). Today `type` returns at its last key, so that snapshot
misses the list. After this change `type` can wait for the page to settle, the way `press` does
(`settle(nav_s=1.5)`), and the snapshot lists the suggestions.

**Default or flag.** The issue decides this by a measurement. If the settle adds more than 1 s per `type` (median, on
the fixture), the settle sits behind a flag and plain `type` stays as on main. A prototype that always settled added
+1.72 s on the combobox and +1.65 s on the plain field, 10 runs each, so the flag form ships: `type --settle`
(`r1-coder/measure/prototype-default.txt`). The floor comes from `nav_s=1.5`: settle never returns sooner while the URL stays
the same, and typing does not change it.

**Out of scope.** Changes to `settle` itself (its poll, its rules, `nav_s`). Picking a suggestion (`click` on the
option line already works). Any other act's settle. Real websites.

**Done when / proof.**
- Unit (`abx/tests/test_type.py`, in the tests commit, red on main): with a fake Chrome on a fake clock, `type --settle`
  reads the page only after its last key event and returns only after the page shows its suggestions; without
  `--settle` nothing reaches Chrome after the last key, as on main.
- Integration (`stealth-check/t_abx.py` checks 217 and 218, in the tests commit): `abx type <ref> "San F" --settle`,
  then `abx snapshot` at once, lists the three options in 3 of 3 fresh loads. The probe saw one mousedown and the
  keydowns of `San F`, so no input happened during the settle.
- Measured: 10 runs of `type` on main and of `type --settle` on the branch, on the combobox and on the plain field.
  The evidence gives the median difference for each field and main's snapshot-after result for comparison
  (`r1-coder/measure/`).
- SKILL.md's `type` entry says `--settle` waits for the page to settle. DECISIONS.md records the measurement and the
  outcome. DESIGN-abx.md's `type` entry names the flag.

**Tier.** small: one module (`cli.py`), one flag, no new CDP method (settle reads the page through the isolated world,
as after `press`). The coder writes the tests first.
