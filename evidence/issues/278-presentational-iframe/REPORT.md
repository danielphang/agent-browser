# #278 abx sees inside an `<iframe role="presentation">`

## What changed
- `abx/abx/cli.py` `read_frames` keeps AX nodes with role `Iframe` or `IframePresentational`. Chrome gives an
  iframe marked `role="presentation"` or `role="none"` the second role (`r1-coder/ax-roles.txt`), so before this
  change `snapshot`, `text` and `wait --text` never looked inside such a frame. All three list frames through
  `read_frames`, and the frame's refs work for `click` like any frame ref.
- `DESIGN-abx.md` (Iframes) names both roles. `skills/browser/SKILL.md` already says iframe content is listed.
- Tests came first in commit 6a48fc9b, added lines only in `abx/tests` and `t_abx.py`. `abx/tests/test_frames.py`
  gains `test_presentational_iframe_is_listed_read_and_waited_on`. `stealth-check/www/frames.html` gains a
  `role=presentation` iframe (`frame.html?name=pres`). `stealth-check/t_abx.py` gains checks 182-185 on it
  (`check_presentational_frame`: wait --text, snapshot, text, click).

## Proof it works
- Issue's Done-when, verifier's gated integration run at f910f893 (`r1-verifier/integration-branch.txt` lines
  133-136). `wait --text "pres frame button"` exits 0 in 0.1 s. `snapshot` lists
  `- iframe "" -> http://127.0.0.1:8771/frame.html?name=pres` with `button "pres frame button" [f3e134]`. `text`
  prints the frame's text under that line, not in the page's text. `click f3e134` exits 0 and the next snapshot
  shows `pres clicked trusted=true`. The coder's two runs show the same four PASS lines (`r1-coder/integration.txt`).
- Main vs branch, full t_abx.py (`r1-verifier/main-vs-branch-integration.txt`): main 424462d6 has 181 PASS,
  0 FAIL; the branch has 185 PASS, 0 FAIL. No check that passes on main fails on the branch. The only new checks
  are the four for #278, and no frame document sets a tell flag in either run.
- Paths the tests miss, main vs branch (`r1-verifier/edge-summary.txt`): `role=none`, cross-site (out-of-process),
  nested two deep, and added 1.5 s late. Main sees none of them. The branch lists each like a plain iframe, and
  click and type land trusted. Vendor-URL and `display:none` presentational frames stay unlisted, as plain ones do.
  No tell flag in any of those runs (`r1-verifier/edge-tells.txt`).
- The new unit case fails on main's code (`r1-verifier/red-on-main.txt`). After `git merge origin/main` (already
  up to date at 424462d6) the full unit suite passes on macOS, 699 passed (`rebased-tests.txt`).
- No test line removed or changed after the tests commit, and no merge commits (`r1-review/tests-untouched.txt`),
  so the test-change rule needs no ruling. No CDP method added.

## Unproven or not exercised
- Focus checks (launch frontmost restore, focus steal, new-tab focus restore). The screen was locked in every
  integration run (`r1-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus
  code (`chrome.py` and `restore_front` flow untouched).
- CI `unit` on Ubuntu fails at this head in about 3 s with no steps run. It fails the same way on main 424462d6
  (run 48051274296), so it is not this change. CI is advisory; the macOS suite above is the gate.
- The coder's two runs had #164 V1/RV1 FAILs with open flake #209's signature (`r1-coder/flakes.txt`). Neither
  appeared in the verifier's runs on main or branch.

## Deferred
- #301: an iframe with any other ARIA role (`region`, `application`, `document`, `group`, `button`, `img`) and an
  `<object>`/`<embed>` page are still listed by no command. Chrome reports them under that role and their AX node
  carries nothing that marks a frame owner (`r1-coder/ax-roles.txt`, `r1-coder/ax-raw.txt`,
  `r1-coder/roles-branch.txt`). The fix needs frame owners from the DOM, close to #218. Out of #278's scope by its
  proposed fix (coder nit C1).
- Verifier nit V1 (no automated test for `role=none`, cross-site, nested or late presentational frames) is noted
  in #301. Low risk: `read_frames`' role test does not depend on origin or depth.
- Reviewer nit R1 (this report and the PR body predated the verifier round) is fixed by this version.

## Decisions made without you
- Merged with CI red, because the same CI job fails on main and the workflow treats CI as advisory.
- Filed one issue (#301) for the out-of-scope roles and dropped the verifier's copy of the same proposal.
- Not at the loop cap and nothing blocking or should-fix open, so no fix wave and no follow-up issue for the nits.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run (full t_abx.py on main)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 6a48fc9b with main's cli.py, test_presentational_iframe_is_listed_read_and_waited_on fails (snapshot lists no `same frame button` under the IframePresentational node), 698 others pass | pass | `r1-coder/red.txt` |
| unit suite on the branch (699 passed) | pass | `r1-coder/unit.txt` |
| issue proof (unit): test_frames.py case with an IframePresentational node: snapshot lists the frame's button as f1e9 under `- iframe "" -> <url>`, text prints its text under that line, wait --text finds it | pass | `r1-coder/unit.txt` |
| issue proof (integration, checks 182-185 on frames.html's role=presentation iframe): wait --text 'pres frame button' exit 0 in 0.1 s; snapshot lists `- iframe "" -> .../frame.html?name=pres` with `button "pres frame button" [f3e134]`; text prints its text under that line and not in the page's; click f3e134 exit 0 and the next snapshot shows `pres clicked trusted=true`. PASS in both runs (integration.txt lines 133-136; integration/transcript.txt lines 2854-2947) | pass | `r1-coder/integration.txt` |
| integration t_abx.py at dde7c719 (lane A, screen locked), two runs back to back: 184 and 183 PASS, 5 not exercised (focus only). The only FAILs are #164 V1 (both runs) and #164 RV1 (run 2), each with open issue #209's signature (the previous command's keyup caught by keys_in's 300 ms lead pad; the typed values are right) on index.html e-ref typing, which never reaches read_frames; main shows the same FAIL lines (flakes.txt). Every probe-wide tell check passes, with the presentational frame's own probe rows included | pass | `r1-coder/flakes.txt` |
| integration run 2 (same code, exit 1): 183 PASS, 5 not exercised; the 2 FAILs are #164 V1 and #164 RV1 with #209's keyup signature (flakes.txt); the four #278 checks pass | pass | `r1-coder/integration-run2.txt` |
| same page, main vs branch, real Chrome 158 headless: main lists no presentational frame in snapshot/text and `wait --text "pres frame button" --timeout 3` exits 1 (repro-main.txt); the branch lists it, wait exits 0, click f3e53 exits 0 and the frame shows `pres clicked trusted=true` (repro-branch.txt) | pass | `r1-coder/repro-branch.txt` |
| tests-untouched: git diff 6a48fc9b -- abx/tests stealth-check/t_abx.py is empty; the tests commit only adds lines there (14 + 30 added, 0 removed) | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-2.txt show com.apple.loginwindow; integration.txt and integration-run2.txt list the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run (full t_abx.py on main) | not-exercised | left to the verifier. The coder ran the full integration on the branch only; repro-main.txt vs repro-branch.txt compares the issue's page only. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore) in both integration runs"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at f910f893: 699 passed, exit 0 (includes test_allowlist: no CDP method off the allowlist) | pass | `r1-verifier/unit.txt` |
| issue proof (unit): the new test_presentational_iframe_is_listed_read_and_waited_on fails on main's code (ref_of finds no 'same frame button' under the IframePresentational node, 1 failed / 37 passed) and passes on the branch (unit.txt) | pass | `r1-verifier/red-on-main.txt` |
| integration t_abx.py on the branch at f910f893 (screen locked): 185 PASS, 0 FAIL, 5 not exercised (focus only), exit 0 | pass | `r1-verifier/integration-branch.txt` |
| issue proof (integration): the four #278 checks on frames.html's role=presentation iframe pass: wait --text 'pres frame button' exit 0 in 0.1 s; snapshot lists `- iframe "" -> .../frame.html?name=pres` with button [f3e134]; text prints it under that line and not in the page's text; click f3e134 exit 0 and the next snapshot shows 'pres clicked trusted=true' (integration-branch.txt lines 133-136; integration-branch/transcript.txt lines 2854-2945) | pass | `r1-verifier/integration-branch.txt` |
| main-vs-branch regression, full t_abx.py: main 424462d6 181 PASS / 0 FAIL / 5 not exercised; branch 185 PASS / 0 FAIL / 5 not exercised. No check that passes on main fails on the branch; the only new checks are the four #278 ones; +6 INFO lines are B6 for the 6 extra commands; no frame document sets a tell flag in either run (8 vs 14 frame documents) | pass | `r1-verifier/main-vs-branch-integration.txt` |
| main-vs-branch, the issue's reproduction and the paths the tests miss (headless Chrome 158, local pages): iframes with role=presentation and role=none, same-origin, cross-site (OOPIF), nested two deep, and added 1.5 s late. On main every one is invisible: wait --text exits 1, snapshot/text omit it, no ref to click or type. On the branch every one has wait/click/type/wait exit 0 with 'clicked trusted=true' and 'typed hello', and its output equals the no-role iframe's once refs and tags are blanked. Vendor-URL presentational frames stay unlisted (challenge exit 3 as for a plain iframe) and display:none ones stay unlisted, on both sides | pass | `r1-verifier/edge-summary.txt` |
| no new automation tell on the paths beyond the tests: probe rows from the 42 frame documents and 32 top pages of both edge runs set no webdriver/cdpEver/cdpNow/legacyEver/untrustedInput/globals/B3-foreign flag; no new CDP method in the diff (one AX-role condition in read_frames) | pass | `r1-verifier/edge-tells.txt` |
| tests-untouched: git log -p --first-parent --no-merges 6a48fc9b..HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits; the tests commit only adds lines there (14 + 30, 0 removed), so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) in both integration runs | not-exercised | screen locked: screen-state.txt and screen-state-main-run.txt show com.apple.loginwindow; integration-branch.txt and integration-main.txt list the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at dcbe0caa (code identical to dde7c719): 699 passed, exit 0; includes test_allowlist | pass | `r1-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 6a48fc9b..HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits, the tests commit removes 0 lines; no ruling needed. The diff adds no CDP method (one AX-role condition; the only Iframe role test in abx/abx is cli.py:457) | pass | `r1-review/tests-untouched.txt` |

### gatekeeper

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict: coder, verifier, reviewer all pass (0 blocking, 0 should-fix) | pass | `gates.txt` |
| full unit suite after `git merge origin/main`, macOS: 699 passed, exit 0 | pass | `rebased-tests.txt` |
