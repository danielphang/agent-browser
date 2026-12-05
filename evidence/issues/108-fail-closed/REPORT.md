# #108 Fail closed: Tab.call on a JS exception, Pacer.after on an active 429 hold

Closes #108

## What changed

- **`Tab.call` fails closed** (`abx/abx/page.py`). `Tab.call` and `Tab.eval` now share `_value()`, which raises
  `CDPError` when the result carries `exceptionDetails`, with the JS exception's description. A click guard
  (STYLE_JS, SCROLLER_JS, COVER_JS) that throws now refuses the click. Before, the thrown error read as "may be
  clicked".
- **StaticText refs are refused in the documented form.** Until now, STYLE_JS threw on every text node. It now returns
  `'not an element'` first, so clicking a StaticText ref ends in `error: not clickable (not an element)` (exit 1,
  nothing clicked). Without this line the user would get a raw `CDPError: TypeError`. That was V1 (should-fix), fixed
  in round 2. `skills/browser/SKILL.md` gains one line explaining the reason.
- **`Pacer.after` keeps a landed domain's hold** (`abx/abx/pace.py`). Suppose an act is paced on site A and lands on
  site B, which has a 429/503 hold. B's slot used to be replaced by a ~2.5 s gap; now it keeps the later of the two.
  The paced domain's own slot is unchanged (see Deferred).
- No CDP method added. The allowlist is unchanged (`r1-review/cdp-methods.txt`). The diff does not touch
  `chrome.py` launch/focus code or the `cli.py` flow around `restore_front`.

## Proof

- **Unit tests.** Three new tests fail on main's code and pass on the branch (`r1-verifier/red-on-main.txt`). The
  full suite passes on the rebased branch: 225 passed (`rebased-tests.txt`).
- **End to end (hold).** This ran real abx with a throwaway Chrome on 9347 and local servers. After a 429 hold on
  `::1`, a click on 127.0.0.1 that lands on `::1` leaves the hold in place (128.5 s). The next `abx open` prints
  `paced: waiting 128.3s`, and the server gets no request (`r2-verifier/branch-run/transcript.txt`,
  `result.json`).
- **Main vs branch** (same repro). Main cuts the hold to ~3 s and lets the retry hit the server; the branch holds.
  Click outcomes are the same on both (`r2-verifier/main-run/transcript.txt`). There is no case where main does
  better.
- **Tests untouched** after the tests commit 97ee195. The one changed line in that commit (the `Pacer.after` row in
  CONTRACT.md) was ruled in DECISIONS.md by the r1 verifier (`r1-verifier/test-diff.txt`).
- **Gates:** every verdict passes `gate.py` (`gates.txt`). The last verifier (r2) passed and the last reviewer (r1,
  which read the final diff at 1c6eeeb) passed.

## Unproven / not-exercised

- **`stealth-check/t_abx.py` integration run:** not run. Another lane owned its fixed ports. The change adds no CDP
  method and was exercised through the real abx CLI on a throwaway Chrome instead.
- **Focus/frontmost checks:** not exercised. The screen was locked (`r1-verifier/screen-state.txt`,
  `r2-verifier/screen-state.txt`: `com.apple.loginwindow`). The diff does not touch launch or focus code.

## Deferred (follow-up #114)

These nits were still open; none is blocking or should-fix:
- **V2/C1:** a hold set on the *paced* domain by another agent during an act is still overwritten. This bug was
  already on main and is a narrow race.
- **V3:** the STYLE_JS `not an element` guard has no automated test.
- **R1:** DESIGN-abx.md does not yet describe the two new behaviours.
- **R2:** the SKILL.md wording for `(not an element)`.

## Decisions made without you

- The paced domain's own slot in `Pacer.after` is left as `now + gap`. A max() there would skew the D1 gap
  distribution. Deferred to #114 (DECISIONS.md, #108 bullet).
- StaticText refs are refused (`not an element`), not made clickable. Making them clickable is #66 / PR #89; whichever
  lands second keeps the guard for non-element refs.
- The four open nits were deferred to #114 rather than given a fix wave (DECISIONS.md, #108 deferral).
- Three proposals from the rounds all described the same `Pacer.after` race. They were merged into one follow-up
  (#114) instead of three issues.

---

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-108-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: 3 new tests fail on main code for the right reason (call does not raise; click goes on to Page.getLayoutMetrics; b.com hold replaced by a 1.8 s gap) | pass | `r1-coder/red.txt` |
| unit suite green after implementation (225 passed) | pass | `r1-coder/unit.txt` |
| no test file changed after the tests commit 97ee195 (empty diff) | pass | `r1-coder/test-diff.txt` |
| issue proof: test_page.py (Tab.call raises on exceptionDetails; click_node refuses with no mouse event) and test_pace.py::test_landing_on_a_held_domain_keeps_its_hold pass | pass | `r1-coder/unit.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A; this coder ran unit tests only. No CDP method added. Real-Chrome proof that STYLE_JS throws on a text node is left to the verifier. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-108-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py", "focus/frontmost checks"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch 9c6ac85 (225 passed, run by the verifier) | pass | `r1-verifier/unit.txt` |
| tests untouched after tests commit 97ee195 (empty diff); the one changed line before it (CONTRACT.md Pacer.after row) ruled in DECISIONS.md | pass | `r1-verifier/test-diff.txt` |
| issue proof (unit): the 3 new tests fail on main code (call does not raise; click goes on; b.com hold replaced) and pass on the branch | pass | `r1-verifier/red-on-main.txt` |
| issue proof (end to end, real abx + throwaway Chrome on 9347 + local [::1] server): after a 429 hold on ::1, a click on 127.0.0.1 that lands on ::1 leaves the hold (118.2 s left); the next `abx open [::1]/ok` announces `paced: waiting 118.0s` and no request reaches the server in 15 s | pass | `r1-verifier/branch-run/transcript.txt` |
| issue proof (end to end): STYLE_JS really throws on text-node refs in Chrome, and the branch refuses them (exit 1, page title unchanged = nothing clicked); visible button still clicked, opacity:0 button still `not clickable (hidden)` | pass | `r1-verifier/branch-run/result.json` |
| main-vs-branch regression run of the same repro.py: main lets the early retry through (hold cut to 2.5 s, `paced: waiting 2.4s`, server hit /ok); branch holds. Click outcomes identical (nothing extra clicked on either side); only the text-ref error message differs (see V1) | pass | `r1-verifier/main-run/transcript.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run by brief: lane A owns its ports (9335/8771). No CDP method added (diff touches only result handling and pacing state). repro.py drove the same abx CLI on a throwaway Chrome on 9347 instead. |
| focus/frontmost checks | not-exercised | screen-state.txt: frontmost = com.apple.loginwindow (screen locked); repro ran anyway, focus not assessed |

Findings:
- **V1** (should-fix) Every StaticText ref (snapshot lists them for visible text) now fails with the raw, undocumented `error: CDPError: TypeError: this.getBoundingClientRect is not a function` (exit 1, plus an error screenshot), where main said `error: not clickable (covered by p)`. skills/browser/SKILL.md documents only `not clickable (hidden|covered by …|off-screen)` and `stale ref`; an agent gets no guidance from the new text. Both refuse and nothing is clicked, so not blocking; the coder's C2 understates it as a nit. — branch-run/transcript.txt lines 45, 87, 129 vs main-run/transcript.txt (same steps: `not clickable (covered by p)` / `(covered by span)`)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-108-coder-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py and real-Chrome StaticText click"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite green after the fix (225 passed) | pass | `rf1-coder/unit.txt` |
| no test file changed after the tests commit 97ee195 (empty diff) | pass | `rf1-coder/test-diff.txt` |
| V1 fix: STYLE_JS run on a stand-in Text node (nodeType 3) in node threw `TypeError: this.getBoundingClientRect is not a function` before (same text as the verifier's Chrome run) and returns 'not an element' after, which click_ref reports as `not clickable (not an element)` | pass | `rf1-coder/repro-after.txt` |
| integration stealth-check/t_abx.py and real-Chrome StaticText click | not-exercised | Not run: the brief restricts this coder to unit tests (lane A owns t_abx.py ports). No CDP method added; the change is one JS line in STYLE_JS. Re-running the verifier's repro.py (StaticText e30/e32/e33 should now print `error: not clickable (not an element)`) is left to the re-verify. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-108-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py", "focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch 959c885, run by this verifier (225 passed, exit 0) | pass | `r2-verifier/unit.txt` |
| tests untouched since tests commit 97ee195 through HEAD 959c885 (empty diff of abx/tests and stealth-check/t_abx.py); no test line changed in the fix wave, so no new DECISIONS.md ruling is needed | pass | `r2-verifier/test-diff.txt` |
| V1 (r1 should-fix) closed end to end: real abx on a throwaway Chrome (9347) and local fixture; the three StaticText refs now fail with the documented `error: not clickable (not an element)` (exit 1, title unchanged = nothing clicked) instead of the raw `CDPError: TypeError`; opacity:0 button still `not clickable (hidden)`; visible button still clicked | pass | `r2-verifier/branch-run/transcript.txt` |
| issue proof, Pacer.after hold (end to end): after a 429 hold on ::1 (132.5 s), a click on 127.0.0.1 landing on ::1 leaves ::1 at 128.5 s; the next `abx open [::1]/ok` says `paced: waiting 128.3s` and the server gets no request in 15 s | pass | `r2-verifier/branch-run/result.json` |
| main-vs-branch regression run of the same repro.py (main 0fecf9a vs branch 959c885): main cuts the hold to 3.1 s and lets the retry hit /ok after `paced: waiting 3.0s`; branch holds. Click outcomes identical on both (same refusals, same single real click on the visible button); only the StaticText refusal wording differs (main `covered by p/span`, branch `not an element`). Nothing where main does better. | pass | `r2-verifier/main-run/transcript.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run by brief: lane A owns its ports. Fix wave adds one JS line in STYLE_JS and one SKILL.md line; no CDP method added. repro.py drove the real abx CLI on a throwaway Chrome on 9347 instead. |
| focus/frontmost checks | not-exercised | screen-state.txt: frontmost = com.apple.loginwindow (screen locked); runs done anyway, focus not assessed |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-108-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite on branch HEAD 1c6eeeb (merge-base = origin/main 0fecf9a), run by the reviewer: 225 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched since tests commit 97ee195 (empty diff); the only removed line vs main is the CONTRACT.md Pacer.after row, ruled in DECISIONS.md by the r1 verifier | pass | `r1-review/test-diff.txt` |
| no CDP method added: allowlist unchanged; the only methods in the added code lines are Runtime.evaluate / Runtime.callFunctionOn, both already sent on main | pass | `r1-review/cdp-methods.txt` |
| issue proof (Done-when): 3 new tests red on main code, green on branch; raw files opened and confirmed (r1-verifier/red-on-main.txt: 3 failed; r1-review/unit.txt: 225 passed); end-to-end hold kept (r2-verifier/branch-run/transcript.txt:273-275 `paced: waiting 128.3s`, no server hit) | pass | `r1-review/../r1-verifier/red-on-main.txt` |
| main-vs-branch regression run (verifier r2's run of repro.py on main 0fecf9a vs branch 959c885; reviewer read the transcripts, did not re-run; the only later commit is evidence) | pass | `r1-review/../r2-verifier/main-run/transcript.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run by brief: lane A owns its ports; reviewer runs unit tests only. |
