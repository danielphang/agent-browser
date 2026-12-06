# #166 A challenge counts once per document

**What changed.** A challenge doubles the pacing multiplier (every gap on every site, capped at 4x, for 24 h). abx
used to double it every time it saw a challenge, so the `abx snapshot` that SKILL.md prescribes after the user's
hand-off counted a still-showing check a second time. One block page plus that one look put every site at 4x. Now
`Run.check_challenge` (`abx/abx/cli.py`) keeps the counted document's `performance.timeOrigin` in the agent state
(`challenge_doc`, read with the existing `DOC_JS` in the isolated world) and counts only:

- a new document (a reload, the next page),
- or one whose identity cannot be read (errs toward slowing down, D7),
- and never on localhost/127.0.0.1 or with `ABX_PACE=0`, where pacing and the 429/503 hold are already off.

The `challenge:` line and exit 3 still come on every look. No new CDP method, no new tell; `pace.py` is unchanged.

**Proof.** Unit (`abx/tests/test_challenge_count.py`, whole commands through `Run.main` + `Run.close` on a fake
Chrome): `open` then two `snapshot`s of one challenge document leave 2.0 (main: 4.0); a new document then gives 4.0;
127.0.0.1 and `ABX_PACE=0` leave 1.0 (main: 4.0); an unreadable document counts. Red at tests commit 3c1f1bc
(`r1-coder/red.txt`), green at ef6221f (`r1-coder/unit.txt`). `r1-coder/mutations.txt` undoes each line of the fix in turn, and each time a test fails.
Integration (`r1-coder/proof.txt`): the 127.0.0.1 block page opened and looked at again hands off twice and leaves 1.0;
a block page on `[::1]` (paced, scratch `ABX_HOME`) opened then snapshotted twice hands off three times and leaves
`pacing.json` `"mult": 2.0`. Main's code gives 4.0 for both. Main vs branch on the same `t_abx.py`: nothing passes on
main and fails on the branch (`r1-coder/main-vs-branch.txt`).

**Decisions made without you** (DECISIONS.md, "#166"): the multiplier stays global (one for every domain), as the
code and DESIGN-abx.md have had it since 730a96a, although DECISIONS.md Round 1 says "per-domain". Global is the
conservative choice, since after a challenge every site goes slower. Undo: key `mult`/`last_challenge` by domain in
`pace.Pacer`. The issue's Done-when asks for 2.0 on a local page and 1.0 on a pace-skipped domain, which conflict
on 127.0.0.1, so the 2.0 proof runs on a local `[::1]` server (as the 429 and caps checks do).

**Unproven / not exercised.** The focus checks (screen locked, `r1-coder/screen-state.txt`); the diff touches no launch
or focus code. Check 114 (#164 combobox) failed once on main's code from the 300 ms key-window flake of open issue #209;
it passed on the branch.

## Checks and findings

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-166-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD ef6221f: 525 passed (520 on main + 5 in test_challenge_count.py) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at HEAD ef6221f: 116 PASS, 0 FAIL, 3 not exercised (screen lock only) | pass | `r1-coder/integration.txt` |
| issue proof (unit, fake Chrome through Run.main + Run.close): red at tests commit 3c1f1bc with main's code (open + 2 snapshots of one document give 4.0, not 2.0; 127.0.0.1 and ABX_PACE=0 give 4.0, not 1.0), green at HEAD; a new document gives 4.0 on both; mutations.txt undoes each line of the fix in turn and a test fails each time | pass | `r1-coder/red.txt` |
| issue proof (integration): 127.0.0.1 block page opened and snapshotted, exit 3 both times, mult 1.0 (main 4.0); [::1] block page (paced, scratch ABX_HOME) opened then snapshotted twice, exit 3 all three times, pacing.json mult 2.0 (main 4.0); existing 'multiplier bumped + screenshot' 2.0 (main 4.0) | pass | `r1-coder/proof.txt` |
| main vs branch, same t_abx.py at 3c1f1bc: no check passes on main and fails on the branch; 4 go FAIL -> PASS (3 #166 checks, plus the #164 combobox check, a known flake: see C1) | pass | `r1-coder/main-vs-branch.txt` |
| tests untouched after the tests commit 3c1f1bc: added lines only (9 added, 0 removed in test_challenge_count.py); the tests commit itself adds lines only vs origin/main (98 + 44, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before both runs; integration.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |
