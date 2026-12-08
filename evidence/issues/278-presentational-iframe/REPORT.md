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
- Issue's Done-when, gated integration run (`r1-coder/integration.txt` lines 133-136, transcript
  `r1-coder/integration/transcript.txt` lines 2854-2947). `wait --text "pres frame button"` exits 0 in 0.1 s.
  `snapshot` lists `- iframe "" -> http://127.0.0.1:8771/frame.html?name=pres` with
  `button "pres frame button" [f3e134]`. `text` prints the frame's text under that line, not in the page's text.
  `click f3e134` exits 0 and the next snapshot shows `pres clicked trusted=true`. The same four checks pass in a
  second run (`r1-coder/integration-run2.txt`).
- Same page in real Chrome 158 (headless, throwaway profile), main vs branch. On main, `snapshot` and `text` list
  only the two titled frames and `wait --text "pres frame button" --timeout 3` exits 1 (`r1-coder/repro-main.txt`).
  On the branch the frame is listed, `wait` exits 0 and the click lands (`r1-coder/repro-branch.txt`).
- The new unit case fails on main's code (`r1-coder/red.txt`). The full unit suite passes on the branch, 699 passed
  (`r1-coder/unit.txt`).
- No new tell: every probe-wide check (no untrusted input, B5, C7/C11, C10, >=10 moves before each mousedown, B3,
  A11) passes in both runs, and they judge the presentational frame too. Its document posted the click as trusted,
  with `cdpEver` false and no foreign B3 frame (`r1-coder/probe-pres-frame.txt`).
- Tests untouched after the tests commit (`r1-coder/tests-untouched.txt`).

## Unproven or not exercised
- Focus checks (launch frontmost restore, focus steal, new-tab focus restore). The screen was locked
  (`r1-coder/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- Full t_abx.py on main for the main-vs-branch regression comparison: left to the verifier.
- Known flake, not this change: t_abx #164 V1 failed in both runs and #164 RV1 in run 2, each with open issue
  #209's signature on `index.html` e-ref typing, which never reaches `read_frames` (`r1-coder/flakes.txt`).

## Out of scope (proposed as a new issue)
An iframe with any other ARIA role (`region`, `application`, `document`, `group`, `button`, `img`) and an
`<object>`/`<embed>` page. Chrome reports those under that role (or `PluginObject`/`EmbeddedObject`), and the AX
node carries nothing that marks a frame owner (`r1-coder/ax-roles.txt`, `r1-coder/ax-raw.txt`). On the branch they
are still not listed (`r1-coder/roles-branch.txt`). Finding them needs frame owners from the DOM, close to what
#218 proposes for `text` and `wait`.

## Decisions made without you
- None beyond the issue's proposed fix.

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
