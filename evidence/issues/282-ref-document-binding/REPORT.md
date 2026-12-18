# #282 report: refs bind to the document a snapshot read, not to its URL

## What changed
- `snapshot` saves the page document's identity (`performance.timeOrigin`, the `DOC_JS` value `act` already reads),
  read before its AX tree, and the same for each out-of-process frame: agent state
  `snapshot: {targetId, doc, frames: [{frame, owner, parent, oopif, doc}]}`. The saved `url` is gone.
- `check_ref` refuses a ref once the tab reads another document, or none. `frame_tab` does the same for each
  out-of-process frame on a frame ref's way to its node (`abx/abx/cli.py`, fix commit `6ec5c9af`). In-process frames
  are not bound themselves. Their nodes are numbered in the parent's process, which never reuses a number, and reading
  one before its AX tree would run script in an in-process vendor frame (TELLS B13).
- Docs: `skills/browser/SKILL.md` (what stales a ref, what keeps it), `DESIGN-abx.md`, `DECISIONS.md`. No CDP method,
  flag, allowlist or tell change.
- Tests first: `1b72c51b` (`abx/tests/test_stale_ref.py`, three `t_abx.py` checks on `stealth-check/www/rows.html`,
  `booking.html`, `step.html`), then `5d1719ff` (one added test, additions only).

## Proof (Done-when)
| Done-when | evidence |
|---|---|
| Fake Chrome that renumbers nodes per process: the old ref is refused with `stale ref, run snapshot` and no input; main presses the node | `r1-coder/red.txt` (main red), `r1-verifier/changed-tests-on-main.txt`, `r1-gatekeeper/rebased-tests.txt` (718 passed) |
| `t_abx.py` with two `*.localhost` sites: the page case and the iframe case are refused | `r1-verifier/integration.txt` checks 187, 189 PASS; SUMMARY 189 PASS, 0 FAIL |
| A ref taken before a replaceState-only click is still accepted | `r1-verifier/integration.txt` check 188 PASS |
| Main vs branch, same script, real Chrome on local pages: main presses `Cancel 8:10 AM` for `Cancel 9:20 AM` and step 2's `Pay $450 now` for step 1's `Help`; the branch refuses both. Branch better on 4 cases, equal on 5, worse on 0 | `r1-verifier/repro-main.txt`, `r1-verifier/repro-branch.txt` |

Gatekeeper: all three verdicts gate `pass` (`r1-gatekeeper/gates.txt`). Spot-checked the raw files behind the
verifier's and reviewer's claims (`r1-gatekeeper/spot-check.txt`): checks 187-189 PASS and SUMMARY 189/0 in
`integration.txt`; main's run shows `clicked: Cancel 8:10 AM` (case A) and `clicked: Pay $450 now` (case D); the
branch's shows `error: stale ref, run snapshot` for both; the branch's own test commits after `1b72c51b` remove no
line. `git merge origin/main` was already up to date at `f988e02e`; the full unit suite then passed on macOS (718).

## Unproven or not exercised
- Focus checks (frontmost restored after launch, no focus steal, restored after new-tab click): the screen was locked
  at every integration run (`r1-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or
  focus code.
- GitHub CI `unit` did not run: the job was not started for an account billing limit (run 48114864287). CI is advisory;
  the local macOS run above is the merge check.

## Test changes
Seven existing lines changed inside the tests commit `1b72c51b` (two state assertions read `doc` for `url`; five
hand-built states gain `"doc": 1.0`). Ruled accepted by the r1 verifier in `DECISIONS.md` ("Ruling: #282 test lines
changed"). After that commit the branch only adds test lines, and it has no merge commits.

## Deferred
- #309: as on main, a ref act checks the page's document before the pacing wait, so a load into a new renderer
  process during the wait is not caught (r1-coder C3, also raised by the r1 review; inferred, not reproduced).
- Nits left as they are, none filed: C1 (ruled), C2 (no-comments by hand), C4 (`text` listings read each
  out-of-process frame's identity), V1 (an eval in a frame that turned into a vendor frame mid-listing; not
  page-visible), V2 (a mutant's label), V3 (one-try identity read refuses refs, never presses wrong), RV1 (dead `url`
  in four test fixtures; dropping it changes test lines).

## Decisions made without you
- `performance.timeOrigin` as the document identity; read before the AX tree; an unknown identity refuses; agent state
  saved by an older abx refuses its refs once; in-process frames unbound (`DECISIONS.md`, #282 entry).
- The seven changed test lines accepted (`DECISIONS.md`, verifier ruling).
- The pacing-window residual deferred to #309 rather than fixed here: main has it too, and the fix moves the check into
  `act`, outside this issue's Done-when.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-282-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 1b72c51b adds test_stale_ref.py (fake Chrome numbering each renderer process's nodes from 1) and three t_abx.py checks; at main's code the 9 new behaviour tests fail for the issue's reasons (old page/frame ref accepted and pressed for click, hover, type; refs printed while a load replaced the document accepted; the replaceState ref refused) and the 2 changed state assertions fail (KeyError 'doc' / no doc saved); every updated fixture still passes on main: 11 failed, 706 passed | pass | `r1-coder/red.txt` |
| full unit suite at 6ec5c9af (cd abx && uv run pytest -q): 718 passed, exit 0 | pass | `r1-coder/unit.txt` |
| tests-untouched diff: after 1b72c51b only test_stale_ref.py gains 14 lines (5d1719ff, additions only); the 7 existing lines the tests commit itself changes are listed for the verifier's ruling (DECISIONS.md #282 entry) | pass | `r1-coder/tests-diff.txt` |
| issue proof, main f988e02e on local *.localhost pages (throwaway Chrome :9437): old `Cancel 9:20 AM` ref after a link to the other site and `open` of the same list URL prints ok and the page shows `clicked: Cancel 8:10 AM`; old step-1 `Help` frame ref after the frame went to step 2 on another site prints ok and step 2 shows `clicked: Pay $450 now`; a ref after a replaceState-only click is refused (stale ref); after `back` (bfcache) an old ref clicks its own row | pass | `r1-coder/repro-main.txt` |
| issue proof, branch, same script: the page and frame cases exit 1 `error: stale ref, run snapshot` and the page shows `clicked: nothing`; the replaceState ref clicks `Cancel 9:20 AM`; after `back` the old ref clicks `Cancel 10:30 AM` (same document). Branch better than main on 3 cases, equal on 1, worse on none | pass | `r1-coder/repro-branch.txt` |
| mutants on a scratch copy (bytecode cache off): URL compare restored, frame identity check removed, page identity read after its AX tree, frame identity read after its AX tree, two unknown identities allowed to match: each killed by the intended test; the unmutated copy passes 11/11 | pass | `r1-coder/mutants.txt` |
| integration t_abx.py (lane A) on the branch code, screen locked: 189 PASS, 0 FAIL, 5 not exercised (focus), exit 0; new checks 187 (page case refused, nothing clicked), 188 (replaceState ref clicks), 189 (frame case refused, nothing clicked) PASS; the old `stale ref refused after navigation` check PASS | pass | `r1-coder/integration.txt` |
| focus checks (front restored after launch, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines. The diff does not touch launch or focus code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-282-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (frontmost restored after launch, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at c1d925c3 (cd abx && uv run pytest -q): 718 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py (lane A) at c1d925c3, screen locked: SUMMARY 189 PASS, 0 FAIL, 5 not exercised (focus only), exit 0; #282 checks 187 (page case refused, `clicked: nothing`), 188 (replaceState ref clicks `Cancel 9:20 AM`), 189 (frame case refused, step 2 `clicked: nothing`) PASS; old `stale ref refused after navigation` PASS; probe webdriver false everywhere, no cdpNow/cdpEver | pass | `r1-verifier/integration.txt` |
| focus checks (frontmost restored after launch, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow at each run (screen locked); integration.txt NOT-EXERCISED lines. The diff touches no launch or focus code |
| tests-untouched diff: after tests commit 1b72c51b only test_stale_ref.py gains 14 lines, 0 removed, no merge commits; the 7 existing lines the tests commit changes are ruled accepted in DECISIONS.md (`Ruling: #282 test lines changed`), backed by the branch's touched test files passing on main's code except the two state assertions that now read `doc` (fixture edits on main's code: changed-tests-on-main.txt) | pass | `r1-verifier/tests-diff.txt` |
| issue proof 1 (unit, fake Chrome renumbering nodes per process): on the branch the old page and frame refs are refused with `stale ref, run snapshot` and no input for click, hover, type; the same tests on main's code fail (main accepts and presses): 10 of 11 test_stale_ref.py cases red on main (branch: unit.txt, 718 passed) | pass | `r1-verifier/changed-tests-on-main.txt` |
| issue proof 2 and 3 (real Chrome 158, two *.localhost sites, local pages): page case and iframe case refused with nothing clicked; a ref taken before a replaceState-only click still clicks its own button (checks 187-189; also repro-branch.txt cases A, B, D) | pass | `r1-verifier/integration.txt` |
| main-vs-branch, same script (vrepro.py, 9 cases, throwaway Chrome :9447): main presses `Cancel 8:10 AM` for the old `Cancel 9:20 AM` ref (A) and step 2's `Pay $450 now` for step 1's `Help` (D), printing ok, and refuses same-document refs after replaceState (B) and a #fragment open (C); the branch refuses A and D with `clicked: nothing` and clicks the right button in B and C. Equal on E/E2 (sandboxed iframes, no allow-scripts: frame refs click on both), F (page served with CSP sandbox: ref clicks on both), G (in-process frame navigates: refused on both), H (out-of-process frame becomes in-process: refused on both). Branch better on 4, equal on 5, worse on 0 (branch run: repro-branch.txt; script vrepro.py; pages repro-pages/) | pass | `r1-verifier/repro-main.txt` |
| coder's five mutants rerun on a fresh git archive of HEAD: each killed by its named test, unmutated copy 11 passed | pass | `r1-verifier/mutants-rerun.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-282-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus checks (frontmost restored after launch, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 22e5e755 (cd abx && uv run pytest -q): 718 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges 1b72c51b..HEAD -- abx/tests stealth-check/t_abx.py shows only added lines (5d1719ff, +14 in test_stale_ref.py), no merge commits; the 7 lines the tests commit changed are ruled in DECISIONS.md (`Ruling: #282 test lines changed`) | pass | `r1-review/tests-diff.txt` |
| issue proof + main-vs-branch (opened the raw files): main presses `Cancel 8:10 AM` for the old `Cancel 9:20 AM` ref and step 2's `Pay $450 now` for step 1's `Help`; branch refuses both with `clicked: nothing` and the replaceState/#fragment refs click their own button; unit red on main for the issue's reason (r1-coder/red.txt: ('None', 39, [... 'Cancel 8:10 AM']) != ('stale ref, run snapshot', 0, [])) | pass | `r1-review/../r1-verifier/repro-branch.txt` |
| integration t_abx.py, verifier's run at c1d925c3 (code identical at HEAD: only DECISIONS.md and evidence changed since): 189 PASS, 0 FAIL; checks 187-189 PASS | pass | `r1-review/../r1-verifier/integration.txt` |
| focus checks (frontmost restored after launch, no focus steal, restored after new-tab click) | not-exercised | ../r1-verifier/screen-state.txt: com.apple.loginwindow (screen locked) at both runs; the diff touches no launch or focus code. Not rerun by the reviewer (code unchanged since: code-since-verifier.txt) |
