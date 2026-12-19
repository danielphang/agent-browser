# #233 REPORT: abx reads and acts on a page Chrome prerendered and then showed in the agent tab

## What changed

After Chrome shows a page it prerendered (`<script type="speculationrules">`), the tab keeps its target id but its
main frame keeps the prerendered page's id. abx used the target id as the main frame id, so Chrome refused every
isolated-world call: on main the activating click printed `settle: timeout` / `url=?`, then `text` was empty,
`snapshot` headed ` · `, every ref was `stale ref`, and the action log had url ''. Now `Tab.frame_id` holds the
frame's id (the target id to start). When Chrome answers `No frame for given id found` for the page, `Tab._world`
reads the main frame id with `Page.getFrameTree` and asks once more. `hit_at`, `off_pane`, `hit_cover` and
`_wheel_point` compare hits with `frame_id`. Code: `abx/abx/page.py` (+20 -10). `Page.getFrameTree` is a new
allowlisted CDP method (read-only, not visible to the page), recorded in DECISIONS.md and TELLS.md B16;
DESIGN-abx.md's "frameId == targetId" invariant is corrected.

## Proof

- Unit: `test_prerender.py` with a fake Chrome whose main frame id differs from the target id. Red on main's code
  (4 fail for the bug, control passes), green on the branch (`r1-coder/red.txt`, `r1-verifier/proof-unit.txt`).
  Mutations M1-M3 each fail a test (`r1-coder/mutation.txt`).
- Real Chrome, main vs branch: throwaway headless Chrome 158, local pages, a confirmed prerender (server logged
  `Sec-Purpose: prefetch;prerender`; the page says `prerendered: true, activated`). The branch's click prints the
  detail url in 2.2 s; text, snapshot, type, hover + scroll, an iframe click, a far click, wait and open all work,
  every act trusted. Main fails each step and does better on none (`r1-verifier/main-vs-branch.txt`,
  `r1-verifier/repro/e2e-branch.txt`, `e2e-main.txt`). Control on a never-prerendered page sends no
  `Page.getFrameTree` in 13 commands (`r1-verifier/repro/e2e-branch-control.txt`).
- No new tell: probe flags unchanged on branch, main and control (`r1-verifier/repro/e2e-branch.txt`).
- Full unit suite after `git merge origin/main` (already up to date): 769 passed on macOS (`rebased-tests.txt`).
- Integration, lane A, screen locked: 214 PASS, 1 FAIL (#164 V1, open flake #209), 6 not exercised
  (`r1-verifier/integration.txt`).
- Gates: coder fail (its own self-flagged C233-1, since ruled), verifier pass, reviewer pass (`gates.txt`).

## Unproven / not-exercised

- **t_abx.py check 216** (the issue's integration proof): not exercised. The screen was locked in all three runs, and a
  hidden window starts no prerender, on main's code too (`r1-coder/repro/spike_headful_*.txt`). The real-Chrome
  proof above is the headless run. One unlocked `t_abx.py` run is owed.
- **Focus checks** (launch frontmost restore, focus steal, new-tab focus restore): not exercised, screen locked
  (`r1-verifier/screen-state-integration.txt`). The diff touches no launch or focus code.

## Test change

`stealth-check/t_abx.py` lines changed after the tests commit b87c3c7d (c77505d6: `check()` gains `locked_out`;
`check_prerender` passes it when no prerender GET was seen). Ruled accepted by the r1 verifier in DECISIONS.md
("Ruling: #233 test lines changed after the tests commit"). `abx/tests` has added lines only. Recomputed by the
gatekeeper: `gatekeeper-tests-untouched.txt`.

## Deferred

- #341 (Follow-up to #233): V233-1, t_abx.py header does not mention `locked_out`; R233-1, the control test does not
  pin "no `Page.getFrameTree` on a never-prerendered page" (`r1-review/mutation-m4.txt`). Both nits.
- Filed from this run, out of scope: #338 (a click in a hidden window on a speculation-rule link does not navigate;
  abx prints ok, main too), #339 (possible tell: `PrerenderingDisabledByDevTools` during an abx command),
  #340 (check 199 failed 1 of 3 loads once under heavy load).

## Decisions made without the user

- The main frame id is re-read on each refusal, not once per command as the issue suggested: the activating click
  changes it mid-command and `back` changes it back (DECISIONS.md #233).
- `Page.getFrameTree` added to the allowlist (DECISIONS.md #233, TELLS.md B16).
- Check 216 reads NOT-EXERCISED on a locked screen when no prerender happened (verifier ruling, DECISIONS.md).
- No separate design-review agent: the r1 reviewer accepted the tier-high design note in INTENT.md with the diff.
- Merged with nits open, before any loop cap, deferred to #341 (DECISIONS.md, gatekeeper entry).

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["issue proof, integration t_abx.py check 216", "tests-untouched, stealth-check/t_abx.py: check() and check_prerender changed after the tests commit (c77505d6: 9 added, 5 removed or changed)", "focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 1, "should_fix": 0, "nit": 6, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit b87c3c7d with main's abx code: the 4 #233 tests fail for the bug (text prints '', snapshot heads ' · ', click on a ref says `stale ref`, the click that shows the page prints `settle: timeout` and `url=?`); the never-prerendered control passes; 765 pass | pass | `r1-coder/red.txt` |
| full unit suite at c77505d6: 769 passed | pass | `r1-coder/unit.txt` |
| issue proof, unit: test_prerender.py, a fake Chrome whose main frame id is not the target id: text prints the shown page's text, snapshot heads with its url and title, a click on a ref presses it, and the click that itself shows the prerendered page prints `url=<detail>` with no `settle:` line | pass | `r1-coder/proof-unit.txt` |
| issue proof, real Chrome: the same sequence on a throwaway headless Chrome 158 with local pages, main's code vs the branch. Branch: the click that shows the prerendered page prints its url (2.1 s), `text` prints its list, `snapshot` heads with its url, the Save click lands trusted, `back` and `open` after it work; the detail page says `prerendered: true, activated` and its GET carried `Sec-Purpose: prefetch;prerender`. Main does better on no step | pass | `r1-coder/main-vs-branch.txt` |
| issue proof, integration t_abx.py check 216 | not-exercised | screen locked (screen-state.txt, screen-state-1.txt: com.apple.loginwindow). A hidden window prerenders nothing, so the activation the check needs never happens: run 1 failed 216 for that reason (integration-1.txt; no prerender target, no GET of the detail page, the link click did not navigate, the same on main's code: repro/spike_headful_main_first.txt vs spike_headful_branch_first.txt; a plain link navigates: spike_headful_branch_second.txt). Run 2 reports it NOT-EXERCISED (integration.txt). Needs one unlocked t_abx.py run |
| integration t_abx.py, lane A, screen locked, run 2 at c77505d6: 213 PASS, 2 FAIL, 6 not exercised; every #233 check and every probe-wide check (A1, B1, B2, B3, B5, C1, C7/C11) passes. Neither FAIL comes from this diff: #164 V1 is open flake #209 (the previous command's keyup, same as 20+ earlier runs incl. one of main); #287 check 199 failed 1 of its 3 loads under heavy background load, passed 3/3 in run 1, and 8/8 on main and 8/8 on the branch when repeated; its path compares the same frame ids as main on a page never prerendered | pass | `r1-coder/flakes.txt` |
| mutations: (M1) no re-read in _world -> 4 #233 tests fail; (M2) hit_cover compares with the target id -> the click test fails; (M3) the iframe path re-reads too -> test_frames' stale-frame test fails; restored -> 54 pass | pass | `r1-coder/mutation.txt` |
| tests-untouched, abx/tests: 0 diff lines after the tests commit b87c3c7d (it added lines only); no merge commits | pass | `r1-coder/tests-untouched.txt` |
| tests-untouched, stealth-check/t_abx.py: check() and check_prerender changed after the tests commit (c77505d6: 9 added, 5 removed or changed) | not-exercised | the coder may not rule a test change; the r1 verifier rules it in DECISIONS.md (finding C233-1; diff in tests-untouched.txt) |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-1.txt show com.apple.loginwindow; integration.txt lists the 5 focus checks NOT-EXERCISED. The diff touches no launch or focus code |

Findings:
- **C233-1** (blocking) Test lines changed after the tests commit, with no ruling yet (Severity e). check() gains `locked_out`: with the screen locked, a check whose precondition the lock prevented reads NOT-EXERCISED, as focus checks already do; unlocked, nothing changes. check_prerender passes locked_out when the detail page's GET carried no `Sec-Purpose: prefetch;prerender`. Every pass condition is unchanged. Without it, every locked run fails 216 because a hidden window prerenders nothing (run 1), on main's code too. — tests-untouched.txt; integration-1.txt (216 FAIL detail: no navigation, Sec-Purpose None); repro/spike_headful_branch_first.txt, spike_headful_main_first.txt, spike_headful_branch_second.txt; repro/check_locked_out.txt (the helper's truth table); integration.txt (216 NOT-EXERCISED)

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof, integration t_abx.py check 216", "focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 253159b0 (cd abx && uv run pytest -q): 769 passed | pass | `r1-verifier/unit.txt` |
| issue proof, unit: test_prerender.py 5 passed on the branch; the same file with main's code (git archive ec78c30a) fails 4 for the bug (empty text, ' · ' header, stale ref, settle: timeout/url=?), control passes | pass | `r1-verifier/proof-unit.txt` |
| issue proof, real Chrome, and main-vs-branch regression run: headless Chrome 158, local pages, a page Chrome prerendered (server logged Sec-Purpose: prefetch;prerender, page says 'prerendered: true, activated') and showed by abx click. Branch: the click prints the detail url in 2.2 s; text, snapshot (url header), type, hover+scroll of a pane, a click inside an iframe, a far click that wheels, wait, and a later open all work, the page records each act as trusted, the action log carries the url. Main: settle: timeout/url=?, empty text, ' · ' header, stale ref on every act, open times out. Main does better on no step (raw runs repro/e2e-branch.txt, repro/e2e-main.txt; script repro/e2e_v.py, repro/trace_abx.py; pages repro/www/) | pass | `r1-verifier/main-vs-branch.txt` |
| control: the same acts on the same page opened directly (never prerendered) on the branch: every act lands, Page.getFrameTree sent 0 times in 13 commands, far click 8.05 s (8.06 s on the activated page) | pass | `r1-verifier/repro/e2e-branch-control.txt` |
| no new automation tell: probe flags on the activated page and its iframe are webdriver=false cdpEver=false untrustedInput=false on branch, main and control; Page.getFrameTree is allowlisted (test_allowlist.py passes) and sent once per command only after Chrome refused the frame id (see the 'probe flags' and 'CDP calls per command' sections) | pass | `r1-verifier/repro/e2e-branch.txt` |
| integration t_abx.py, lane A, screen locked, at 253159b0: 214 PASS, 1 FAIL, 6 not exercised. The FAIL is #164 V1 (open flake #209, also failed in both coder runs and on main before); every other gating check passes, including all probe-wide checks (line 36 FAIL #164 V1; line 901 SUMMARY; screen state in screen-state-integration.txt) | pass | `r1-verifier/integration.txt` |
| issue proof, integration t_abx.py check 216 | not-exercised | screen locked (screen-state-integration.txt: com.apple.loginwindow). A hidden window starts no prerender: detail GET Sec-Purpose='' and the link click stayed on the list page, so 216 reads NOT-EXERCISED (integration.txt line 183). Needs one unlocked t_abx.py run |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt, screen-state-integration.txt (com.apple.loginwindow); integration.txt lines 4, 228, 233-235. The diff touches no launch or focus code |
| tests-untouched: abx/tests has 0 removed or changed lines after the tests commit b87c3c7d; t_abx.py has 5 changed lines in c77505d6 (check() locked_out, check_prerender), ruled accepted by this verifier in DECISIONS.md ('Ruling: #233 test lines changed after the tests commit'); no merge commits | pass | `r1-verifier/tests-untouched.txt` |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 5c49690b (cd abx && uv run pytest -q): 769 passed | pass | `r1-review/unit.txt` |
