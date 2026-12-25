## P1

A ref act now refuses with `stale ref, run snapshot` and sends no input when the ref's document loads anew in another renderer process during the act's pacing wait (#309).

### The bug

A ref act checked the page's document before `act` slept for its pacing turn. For `type`, `select` and `upload`, it also checked the ref's out-of-process frames at that point. If the same URL loaded into a new renderer process during that sleep, the old backend id went to another node, and abx pressed that node and printed ok. In a real Chrome on main, 3 of 3 runs pressed Cancel 8:10 AM for the snapshot's Cancel 9:20 AM.

### The fix

- `check_ref` now also checks the out-of-process frames this command has attached.
- `act` runs `check_ref` again right after `pacer.before` when the command checked a ref.

### Tests and evidence

- New tests cover page refs and a frame ref of `type`. On main's code, the page cases and the frame case of `type` press or move onto another node.
- The full unit suite passed with 1047 tests at the fix commit, and again with 1047 after review fix wave 1.
- Integration on lane A ports gave 267 PASS, 0 FAIL and 12 not exercised because the screen was locked.
- In a real Chrome, main pressed the wrong row 3 of 3 times and the branch refused 3 of 3 times.
- Mutants and the tests-untouched diff are in `evidence/`.

### What is not covered

- Page refs of `select` and `upload` have no unit test.
- An `upload` on a cross-site frame ref is refused before the wait.

### Review

Code review round 2 passed with fixes. Its one should-fix found that REPORT.md and this description misstated the `select` and `upload` coverage, and REPORT.md now matches the code (R2-1). The four empty r1-verifier `.log` files are removed (R2-4). Three nits are deferred to #424, and DECISIONS.md records the deferral. The branch has origin/main merged in.

### Files outside evidence/

```
 DECISIONS.md                | 36 +
 DESIGN-abx.md               |  2 +
 abx/abx/cli.py              | 17 +-
 abx/tests/test_stale_ref.py | 72 +
```

## P2

Five PRs merged on main overnight. The notes mark nothing as waiting on you, though two open items may be worth a look.

### Merged since midnight (+0800)

- 00:35: `back` works in a tab that is still loading or has crashed (#334, PR #417).
- 04:49: `type` refuses when keys sent into a mention chip leave the editor's text unchanged (#228, PR #419).
- 05:39: An autocomplete suggestion-list fixture landed, with checks and a SKILL.md recipe (#356, PR #418).
- 06:58: A ref act checks the ref's documents again after the act's pacing wait (#309, PR #422).
- 07:40: A range slider fixture landed, with checks and a SKILL.md keyboard recipe (#357, PR #423).

### Open items

- The ref-check fix (#309) has no integration run on the merged branch. The gatekeeper marked `t_abx.py` as not exercised there, focus checks included. The rounds before the merge gave 267 PASS, 0 FAIL and 12 not exercised because the screen was locked.
- The page saw three consecutive key holds of exactly 82.7 ms in one `t_abx.py` load with the screen locked. The slider reviewer raised this, and it is open in #425.

### Nits deferred at merge

- Mention-chip fix: two review nits went to #420.
- Autocomplete fixture: nits went to #421.
- Ref-check fix: three nits went to #424.
- Slider fixture: four nits went to #426.

These notes are as of 07:40.
