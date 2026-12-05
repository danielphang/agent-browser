Closes #11

# #11: close JS dialogs (alert/confirm/prompt) instead of handing off

**Status: merged under the merge rule (burn-down loop 3, gatekeeper).** The last verifier gate (`c2-verifier`) and
the last reviewer gate (`r3-review`, which read the final code diff) are both `pass`; only nits remain, deferred to
#150. All gates: `gates.txt`. Paths below are relative to `evidence/issues/11-close-js-dialogs/`.

## What changed
- `abx/abx/cdp.py`: event handlers (`CDP.handlers`) run while a call waits for its reply; `post()` sends a message
  without waiting. A click's `mouseReleased` gets no reply until the dialog is closed, so the handler answers the
  dialog while that call waits. Handler pauses do not count against the call's timeout (review R1), but a call never
  waits past twice its timeout (R5/RV1: a page that re-asks forever now ends in exit 3 instead of hanging).
- `abx/abx/cli.py`: every act command (`open click type press scroll back hover select`) sends `Page.enable` with
  focus emulation (`ready_tab`, also after adopting a new tab). `Run.on_dialog` waits `human.dialog_ms` (0.7-4.3 s),
  then answers per `--dialog accept|dismiss` (default dismiss; accepting a prompt returns its default text) and prints
  `dialog: <type> "<text>" -> accepted|dismissed`, in the order the dialogs opened.
- Allowlist: `Page.enable`, `Page.handleJavaScriptDialog`, event `Page.javascriptDialogOpening` (DECISIONS.md,
  TELLS.md B12).
- Docs: `skills/browser/SKILL.md` (JS dialogs section, `dialog:` line, exit-3 wording), README, DESIGN-abx.md,
  `abx/tests/CONTRACT.md`.
- Tests: `abx/tests/test_dialog.py` (new), allowlist entries, 5 dialog checks in `stealth-check/t_abx.py` with
  `stealth-check/www/jsdialog.html`.

## Proof (Done-when: local page with alert/confirm/prompt; abx reports the text and closes it; no new tells)
- `c2-verifier/e2e-branch.txt` (=== E1): `abx click` on alert, confirm, `confirm --dialog accept`,
  `prompt --dialog accept` each exit 0 with a `dialog:` line carrying the text; the page shows `alert closed`,
  `confirm false`, `confirm true`, `prompt "probe default"`. Main on the same page exits 3 after ~16 s with the dialog
  left open (`c2-verifier/regression-summary.txt`).
- `c2-verifier/integration-rerun.txt`: the 5 `dialog:` rows PASS (page-measured open time 1011-1949 ms, >= 500),
  `probe: no cdpNow/cdpEver — hits=0`, summary 91 PASS, 0 FAIL, 3 not exercised (lock-forced).
- R1/V5 (4 long confirms from one click) fixed: exit 0, 4 of 4 accepted (`c2-verifier/e2e-branch.txt` E5).
- R5/RV1 (re-asking page hung forever) fixed: exit 3 after 32 s with the dialog lines (`c2-verifier/e2e-branch.txt` E6).
- Unit suite on the rebased branch: 406 passed (`rebased-tests.txt`).
- Tests untouched since the tests commit except 2 lines, both ruled accepted in DECISIONS.md
  (`c2-verifier/test-diff.txt`, `r3-review/test-diff.txt`).
- Gatekeeper spot checks: opened `c2-verifier/e2e-branch.txt` E1, `c2-verifier/integration-rerun.txt` (dialog rows,
  probe line, summary), `r3-review/unit.txt` (406 passed) and `r3-review/test-diff.txt`; each says what its verdict
  claims.

## Unproven / not-exercised
- **Focus checks** (frontmost restored after launch / new-tab click, no focus steal while a dialog is open): not
  exercised in any round, the screen was locked (`c2-verifier/screen-state.txt` = `com.apple.loginwindow`). The diff
  adds `Page.enable` to the act flow next to `chrome.frontmost()` / `restore_front` in `cli.py`, so one unlocked
  `t_abx.py` run on main should clear it (tracked in #150).
- The first c2 integration run had one FAIL in the unrelated #34 wait-popup check (passed on rerun and in the coder's
  run): filed as #149.
- No real sites were used (none allowed in this loop).

## Deferred
- **#150** (Follow-up to #11): RV3-2 (report may claim an answer if someone closes the dialog during the pause;
  assumption, not reproduced), R2/V4-4 (use `self.tab.rng`), V4-3 (line wrap), V4-1 (re-asking page hands off after
  ~32 s vs ~16 s on main), V6 (dialog line after `url=` during the challenge check; not re-checked since r3), and the
  unexercised focus checks.
- **#149**: flaky #34 check in `t_abx.py`.
- V1 (r1, a new tab's load-time dialog) was split out as #55 (closed not planned); SKILL.md documents it as a hand-off.

## Decisions made without the user
- **No `abx dialog accept|dismiss` command** (the issue asked for one): a new process cannot close a dialog it did
  not see open (`r1-coder/spike*.txt`). Every act command takes `--dialog accept|dismiss` instead.
- **Default is dismiss (Cancel)**, the conservative answer, because OK may commit something.
- **Two new CDP methods** (`Page.enable`, `Page.handleJavaScriptDialog`) on act sessions; possible tell recorded as
  TELLS B12; the probe shows no cdpNow/cdpEver.
- **Dialog pauses capped at twice a call's timeout**: a re-asking page hands off after ~32 s instead of ~16 s on main,
  but every dialog is reported.
- **Rebase test-line changes** (allowlist comment B11->B12; site-notes FakeCDP also accepts `Page.enable`) ruled
  accepted by the c2 verifier (DECISIONS.md).
- **Merged with nits open and focus checks not exercised**, deferred to #150 (DECISIONS.md, #11 gatekeeper entry).

---

### r1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-11-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus: no focus steal during dialog commands (lsappinfo)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| spike: Page.handleJavaScriptDialog without Page.enable -> 'No dialog is showing'; Page.enable after the dialog opened times out and still cannot close it | pass | `r1-coder/spike1-new-session.txt` |
| spike: Page.enable before the dialog -> javascriptDialogOpening (type/message/defaultPrompt) and handleJavaScriptDialog closes alert/confirm/prompt with the chosen answer; an unanswered dialog outlives its session and a new session cannot close it | pass | `r1-coder/spike2-enable-first.txt` |
| tests first: test_dialog.py red on the tests commit (16 failed, 133 passed) | pass | `r1-coder/red.txt` |
| unit suite green (cd abx && uv run pytest -q): 149 passed, exit 0 | pass | `r1-coder/unit.txt` |
| no test file changed after the tests commit 80a526b (abx/tests, stealth-check/t_abx.py): empty diff | pass | `r1-coder/test-diff.txt` |
| integration: alert/confirm(default dismiss)/confirm --dialog accept/prompt --dialog accept each closed and reported with text; page result alert closed / confirm false / confirm true / prompt "probe default"; each command < 4.1 s | pass | `r1-coder/integration.txt` |
| integration: page-measured dialog open time >= 500 ms (1747, 1838, 1825, 1574 ms) | pass | `r1-coder/integration.txt` |
| integration: probe no cdpNow/cdpEver (hits=0, dialog page included), webdriver false, no untrusted input, B5 ok on dialog.html | pass | `r1-coder/integration/probe-abx.jsonl` |
| integration: all other pre-existing gating checks pass (47 PASS; only the 3 focus checks fail as NOT EXERCISED) | pass | `r1-coder/integration.txt` |
| focus: no focus steal during dialog commands (lsappinfo) | not-exercised | Screen was locked (frontmost=com.apple.loginwindow) during the integration run; t_abx.py marks the 3 focus checks NOT EXERCISED (integration.txt). Whether Chrome's native tab-modal dialog activates the window for its ~1-2 s is unproven. |
| manual e2e on a throwaway Chrome (port 9341): confirm default dismiss, prompt accept, beforeunload dismissed -> open fails net::ERR_ABORTED with the dialog line, beforeunload --dialog accept -> navigates | pass | `r1-coder/e2e-out.txt` |
| doc updates: SKILL.md (JS dialogs, output line, exit-3 wording), README, DESIGN allowlist, TELLS B11, DECISIONS entry | pass | `r1-coder/doc-diff.txt` |

Findings:
- **C1** (should-fix) Deviation from the issue text: there is no `abx dialog accept|dismiss` command. A dialog can only be closed from the CDP session that had Page.enable on before it opened, and abx reconnects per command, so a separate command could never close it. Shipped instead: `--dialog accept|dismiss` on every act command (default dismiss); the agent re-runs the act with --dialog accept. The orchestrator/user should confirm this interface and the default. — spike2-enable-first.txt (last block), spike1-new-session.txt

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-11-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus: no focus steal while a dialog is open/answered (lsappinfo)", "between-commands dialog still hands off with exit 3 (unchanged behaviour)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 149 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| tests untouched since tests commit 80a526b (abx/tests, stealth-check/t_abx.py): empty diff; 80a526b only adds tests/allowlist/dialog page | pass | `r1-verifier/test-diff.txt` |
| integration t_abx.py: 5 dialog checks PASS (alert closed+reported; confirm default dismiss; confirm --dialog accept; prompt accept -> default text; page-measured open ms [1807,1393,1529,1098] >= 500) | pass | `r1-verifier/integration.txt` |
| integration: probe webdriver false, cdpNow/cdpEver hits=0, no untrusted input, B5 ok incl. /dialog.html; all 47 non-focus checks PASS (exit 1 only from the 3 focus checks NOT EXERCISED) | pass | `r1-verifier/integration/probe-abx.jsonl` |
| e2e V1: `open` of a page that alert()s during load -> exit 0, `dialog: alert "Alert on load" -> dismissed`, page saw it open 1618 ms; main's abx on the same page exits 3 after 18 s (fixed by this change) | pass | `r1-verifier/e2e-out.txt` |
| e2e V1 baseline on main (6182310): onload alert -> exit 3 hand-off; new-tab-onload alert -> exit 3 | pass | `r1-verifier/e2e2-out.txt` |
| e2e V2/V3: one click opens alert, confirm (unicode/emoji text), prompt in sequence -> all three closed and reported, page results 'chain false null' (default) and 'chain true "dflt"' (--dialog accept) | pass | `r1-verifier/e2e-probe-summary.txt` |
| e2e V4: 400-char confirm message -> pause capped, command 6.4 s, exit 0, page 'long false' | pass | `r1-verifier/e2e-out.txt` |
| e2e V5/V6: `type` whose 2nd char alerts -> closed, all 3 chars typed ('abc'); `press Enter --dialog accept` on a form whose submit confirm()s -> 'submit true' | pass | `r1-verifier/e2e-probe-summary.txt` |
| e2e V9: confirm in a same-origin iframe and in a cross-site OOPIF (localhost vs 127.0.0.1) both reported and accepted; screenshot shows 'frame confirm true' twice | pass | `r1-verifier/v9-frames.png` |
| e2e probe: every page load cdpNow=false, cdpEver=false, webdriver=false, untrustedInput=false, inputHidden=0, inputUnfocused=0 (no new tell from Page.enable) | pass | `r1-verifier/e2e-probe-summary.txt` |
| e2e V8: link opens a new tab whose page alert()s on load -> NOT closed: exit 3 after 17.6 s and later commands exit 3 (same as main; dialog opened by the act but in the adopted tab, before its Page.enable) | pass | `r1-verifier/e2e-out.txt` |
| focus: no focus steal while a dialog is open/answered (lsappinfo) | not-exercised | Screen locked during all runs (frontmost=com.apple.loginwindow, screen-state.txt); t_abx.py marks its 3 focus checks NOT EXERCISED (integration.txt). |
| between-commands dialog still hands off with exit 3 (unchanged behaviour) | not-exercised | V7/V7b (e2e2-out.txt, e2e2-probe-summary.txt): the late alert opened while the page was hidden (locked screen) and Chrome closed it by itself ('late closed' with no abx command running, vis=hidden), so the hand-off path could not be reached. |

Findings:
- **V1** (should-fix) A dialog the act causes in a NEW tab (link target=_blank to a page that alert()s while loading) is not closed: adopt_new_tab sends Page.enable only after the dialog is already open, so the click exits 3 after ~17 s and every later command exits 3 until the user closes it. Not a regression (main behaves the same, e2e2-out.txt), but the shipped wording promises the act's own dialogs are closed, so an agent will be surprised by the exit 3 on such a click. — e2e-out.txt (=== V8), e2e2-out.txt (=== V8-main)

### r2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-11-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus: no focus steal / frontmost restored (3 lsappinfo checks)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V2 reproduced before fix: three on_dialog calls (first, second, third) report newest first | pass | `r2-coder/v2-repro-before.txt` |
| V2 fixed: on_dialog appends, report order is first, second, third | pass | `r2-coder/v2-repro-after.txt` |
| V2 e2e (throwaway Chrome 9347, local chain.html): before fix prompt/confirm/alert; after fix alert, confirm, prompt, then url= line | pass | `r2-coder/e2e-after.txt` |
| V8 reproduced: click on a target=_blank link whose page alerts on load exits 3 after ~17 s; next snapshot exits 3 (unchanged after fix, as expected; now documented) | pass | `r2-coder/e2e-before.txt` |
| V8 doc: SKILL.md JS dialogs paragraph and exit-3 bullet say a new tab's load-time dialog is a hand-off | pass | `r2-coder/fix-diff.txt` |
| unit suite green (cd abx && uv run pytest -q): 149 passed, exit 0 | pass | `r2-coder/unit.txt` |
| no test file changed since tests commit 80a526b | pass | `r2-coder/test-diff.txt` |
| integration (t_abx.py): 47 PASS incl. all dialog checks; same 3 focus checks as r1 not exercised | pass | `r2-coder/integration.txt` |
| focus: no focus steal / frontmost restored (3 lsappinfo checks) | not-exercised | Screen locked (frontmost=com.apple.loginwindow) during the run; t_abx.py marks them NOT EXERCISED (integration.txt lines 4, 53, 55). |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-11-verify", "round": 2, "role": "verifier", "failed_checks": ["e2e R1: a dialog that opens just as the act ends is answered without being reported (3/3 runs with --dialog accept: loop 5 r=true answered ~40 ms before the click ended, output lists loop 1-4 only; also with default dismiss in e2e-out.txt R1)"], "not_exercised": ["focus: no focus steal while a dialog is open/answered (lsappinfo)", "between-commands dialog still hands off with exit 3 (unchanged behaviour)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 149 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| tests untouched since tests commit 80a526b (abx/tests, stealth-check/t_abx.py): empty diff | pass | `r2-verifier/test-diff.txt` |
| integration t_abx.py: 5 dialog checks PASS (alert reported; confirm default dismiss; confirm --dialog accept; prompt accept -> default text; page-measured open ms [1528,1705,1734,1227] >= 500); 47 PASS, only the 3 focus checks fail as NOT EXERCISED | pass | `r2-verifier/integration.txt` |
| integration probe: webdriver false, cdpNow/cdpEver hits=0, no untrusted input, B5 ok incl. /dialog.html | pass | `r2-verifier/integration/probe.jsonl` |
| r1 V2 fix re-checked: 4 chained confirms from one click reported in the order they opened (loop 1..4), before the url= line | pass | `r2-verifier/e2e-out.txt` |
| e2e R2: `scroll down` whose scroll handler alert()s -> exit 0, `dialog: alert "You scrolled" -> dismissed`, page result 'scroll alert closed' | pass | `r2-verifier/e2e-probe-summary.txt` |
| e2e R3: prompt with no default text, --dialog accept -> page gets "" (probe fields result 'empty ""') | pass | `r2-verifier/e2e-probe-summary.txt` |
| e2e R4: `back` from a page with beforeunload (after real typing) -> default dismiss stays on leave.html and reports `dialog: beforeunload "" -> dismissed`; `back --dialog accept` goes back to more.html | pass | `r2-verifier/e2e-out.txt` |
| e2e R1/R1b: dialogs answered inside the act wait a human time (page openms 1009-1417 ms short msg, 3979-4266 ms for 100+ char msg) and long-message pauses complete within the act | pass | `r2-verifier/e2e-probe-summary.txt` |
| e2e probe on all verifier pages (late, more, leave): webdriver/cdpNow/cdpEver/untrustedInput false, inputHidden=inputUnfocused=0 on every line (0 tell hits) | pass | `r2-verifier/e2e-probe-summary.txt` |
| e2e R1: a dialog that opens just as the act ends is answered without being reported (3/3 runs with --dialog accept: loop 5 r=true answered ~40 ms before the click ended, output lists loop 1-4 only; also with default dismiss in e2e-out.txt R1) | fail | `r2-verifier/e2e-r1accept-out.txt` |
| focus: no focus steal while a dialog is open/answered (lsappinfo) | not-exercised | Screen locked during all runs (frontmost=com.apple.loginwindow, screen-state.txt); t_abx.py marks its 3 focus checks NOT EXERCISED (integration.txt). |
| between-commands dialog still hands off with exit 3 (unchanged behaviour) | not-exercised | With the screen locked the page is hidden once abx detaches and Chrome closes the dialog itself (loop 6: openms 0-1, vis hidden, r=false in e2e-probe-summary.txt / e2e-r1accept-out.txt), so the hand-off path cannot be reached. |

Findings:
- **V3** (should-fix) The dialog handler stays registered while close() calls Target.getTargets. A Page.javascriptDialogOpening event that arrives after the act's last call (a page opening a confirm right as the act ends) is answered during close(), but `out` was already built from self.lines in Run.main, so the `dialog:` line is never printed. With --dialog accept this accepts a confirm the agent never saw (3/3 runs), contrary to SKILL.md 'Read the dialog text first: OK ... is a commit'. With a long message (pause > 3 s) the sleep is cancelled by the 3 s timeout instead (the coder's C2) and state['seen'] is not saved. — e2e-r1accept-out.txt (each run: output lists loop 1-4 accepted; probe shows loop 5 r=true answered 30-40 ms before the click command ended); e2e-out.txt R1 (default dismiss, same)

### r3-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-11-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus: no focus steal / frontmost restored (3 lsappinfo checks)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V3 reproduced before fix (throwaway Chrome 9361, verifier's late.html, --dialog accept): run 1 output lists loop 1-4 while the probe log shows loop 5 answered r=true about 60 ms before the click ended, unreported | pass | `r3-coder/e2e-v3-before.txt` |
| V3 red: new unit test test_close_does_not_answer_a_late_dialog fails with the cli.py fix stashed | pass | `r3-coder/red.txt` |
| V3 fixed e2e: output lists loop 1-4, probe log has no loop 5 answer (left open), state file still saved with seen; the next command gets the existing exit-3 hand-off 'page not responding (JS dialog open...)' | pass | `r3-coder/e2e-v3-after.txt` |
| V4 doc: SKILL.md now says a dismissed Leave-site makes `open` fail with net::ERR_ABORTED and `back` print the same url= (matches r2-verifier e2e-out.txt R4 and r1-coder e2e-out.txt) | pass | `r3-coder/fix-diff.txt` |
| unit suite green (cd abx && uv run pytest -q): 150 passed, exit 0 | pass | `r3-coder/unit.txt` |
| tests only added since tests commit 80a526b (no removed lines in abx/tests) | pass | `r3-coder/test-diff.txt` |
| integration (t_abx.py): 47 PASS incl. all 5 dialog checks; same 3 focus checks not exercised as r1/r2 | pass | `r3-coder/integration.txt` |
| focus: no focus steal / frontmost restored (3 lsappinfo checks) | not-exercised | Screen locked (frontmost=com.apple.loginwindow) during the run; t_abx.py marks them NOT EXERCISED (integration.txt). |

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "issue-11-verify", "round": 3, "role": "verifier", "failed_checks": ["e2e E5: one click handler opening 4 long (100+ char) confirms synchronously -> closed and reported without exit 3"], "not_exercised": ["focus: no focus steal while a dialog is open/answered (lsappinfo)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 150 passed, exit 0 | pass | `r3-verifier/unit.txt` |
| tests since tests commit 80a526b: additions only (0 removed lines in abx/tests, stealth-check/t_abx.py); the one addition is r3's test_close_does_not_answer_a_late_dialog | pass | `r3-verifier/test-diff.txt` |
| r3's new unit test is red without the fix (copy of abx/ with `self.cdp.handlers.clear()` removed: 1 failed, Page.handleJavaScriptDialog posted) | pass | `r3-verifier/red-without-fix.txt` |
| integration t_abx.py: 47 PASS incl. 5 dialog checks (alert/confirm dismiss/confirm accept/prompt default; page-measured open ms [1791,1534,1603,1221]); probe webdriver false, cdpNow/cdpEver hits=0, B5 ok on /dialog.html; only the 3 focus checks FAIL as NOT EXERCISED | pass | `r3-verifier/integration.txt` |
| e2e E1 (throwaway Chrome 9371, local dialog.html): alert/confirm/confirm --dialog accept/prompt --dialog accept each closed and reported with text; page recorded 'alert closed', 'confirm false', 'confirm true', 'prompt "probe default"', open 1591-1750 ms | pass | `r3-verifier/e2e-probe-summary.txt` |
| e2e E2-accept (r2 V3 re-check): output lists loop 1-4 accepted; probe log has no unreported answer; state file still saves seen; next command gets the documented exit-3 hand-off | pass | `r3-verifier/e2e-out.txt` |
| e2e E2-dismiss: every answer the page logged (loop 1-5) appears in abx output; loop 6 closed by Chrome with vis=hidden after detach (locked screen), not by abx | pass | `r3-verifier/e2e-out.txt` |
| e2e E3 (r2 V4 re-check): `back` with Leave-site dismissed prints the same url= (leave.html), exit 0; `back --dialog accept` goes to more.html — matches the corrected SKILL.md sentence | pass | `r3-verifier/e2e-out.txt` |
| e2e E4: one click handler opening 4 short confirms synchronously -> all 4 reported and accepted, page 'chain true,true,true,true' | pass | `r3-verifier/e2e-out.txt` |
| e2e E5: one click handler opening 4 long (100+ char) confirms synchronously -> closed and reported without exit 3 | fail | `r3-verifier/e2e-out.txt` |
| e2e probe: 75 probe.js lines on dialog/late/more/leave/sync pages, 0 hits for webdriver/cdpNow/cdpEver/untrustedInput/inputHidden/inputUnfocused | pass | `r3-verifier/e2e-probe-summary.txt` |
| focus: no focus steal while a dialog is open/answered (lsappinfo) | not-exercised | Screen locked (frontmost=com.apple.loginwindow, screen-state.txt); t_abx.py marks its 3 focus checks NOT EXERCISED (integration.txt lines 4, 53, 55). |

Findings:
- **V5** (should-fix) The human pause of every dialog answered during one CDP call counts against that call's 15 s timeout. A handler that opens dialogs back to back (here 4 confirms with 100+ char messages, ~4 s pause each) blows the timeout while the mouse-release call is still waiting: the click exits 3 with 'page not responding (JS dialog open...)' after accepting 3 dialogs, the 4th is left open and every later command exits 3 — the issue's own symptom. Needs >=4 long or ~11 short dialogs from one synchronous handler, so rare on real sites, but reproduced 1/1. — e2e-out.txt (=== E5: click exit 3 after 15974 ms with 3 dialog lines; probe answers long 1-3 only; next snapshot exit 3); www/sync.html

### r4-verifier — verifier round 4

gate: `{"gate": "pass-with-fixes", "stage": "issue-11-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py", "focus: no focus steal while a dialog is open/answered"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 27563bc (cd abx && uv run pytest -q): 150 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| tests since tests commit 80a526b: 0 removed/changed lines in abx/tests and stealth-check/t_abx.py (additions only, no DECISIONS.md ruling needed) | pass | `r4-verifier/test-diff.txt` |
| issue proof (E1, throwaway Chrome 9381, local dialog.html): alert dismissed, confirm dismissed (default), confirm --dialog accept, prompt --dialog accept each closed and reported with type and text, exit 0; page recorded 'alert closed', 'confirm false', 'confirm true', 'prompt "probe default"', open 1058-1783 ms (>= 500); probe 0 hits for webdriver/cdpNow/cdpEver/untrustedInput/inputHidden/inputUnfocused | pass | `r4-verifier/e2e-branch.txt` |
| regression main (1ec5375, git archive copy) vs branch on the same e2e.sh: main's click on Alert exits 3 after 16 s with the alert left open and every later command exits 3, page fields stay empty; main has no --dialog flag (exit 2). Branch closes and reports all four. E5 sync.html: main cannot run it (--dialog unknown, exit 2), branch accepts 3 of 4 then exits 3 (V5). Main does not do better than the branch on any step. | pass | `r4-verifier/e2e-main.txt` |
| integration t_abx.py | not-exercised | No browser-behaviour change since the r3 verifier's integration run (fix-wave-diff.txt: code identical to 05facac, only REPORT.md/gates.txt added); r3-verifier/integration.txt covers this exact code. Not re-run to keep the single-lane rule for fixed port 9335. |
| focus: no focus steal while a dialog is open/answered | not-exercised | Screen locked: screen-state.txt shows bundleID com.apple.loginwindow. |

Findings:
- **V5** (should-fix) Still open: no fix wave landed after r3 (branch HEAD 27563bc = the r3 gatekeeper commit; code identical to 05facac). Dialog human pauses still count against the waiting CDP call's 15 s timeout, so one click handler that opens 4 long confirms back to back exits 3 after accepting 3, leaves the 4th open, and the next command exits 3. Reproduced again 1/1. — e2e-branch.txt (=== E5: click exit 3 after 15961 ms with 3 dialog lines; probe answers long 1-3 only, openms 3710-4103; next snapshot exit 3 after 15108 ms); fix-wave-diff.txt

### r5-verifier — verifier round 5

gate: `{"gate": "pass-with-fixes", "stage": "issue-11-verify", "round": 5, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py", "focus: no focus steal while a dialog is open/answered"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 07f82f7 (cd abx && uv run pytest -q): 150 passed, exit 0 | pass | `r5-verifier/unit.txt` |
| tests since tests commit 80a526b: 0 removed/changed lines in abx/tests and stealth-check/t_abx.py (23 added lines in test_dialog.py only; no DECISIONS.md ruling needed) | pass | `r5-verifier/test-diff.txt` |
| issue proof (E1, throwaway Chrome 9381, local dialog.html): alert dismissed, confirm dismissed (default, with --dialog accept hint), confirm --dialog accept, prompt --dialog accept each closed and reported with type and text, exit 0; page recorded 'alert closed', 'confirm false', 'confirm true', 'prompt "probe default"', open 1169-1886 ms; probe 0 tell hits (page answers and tells in e2e-probe-summary.txt) | pass | `r5-verifier/e2e-branch.txt` |
| regression main (1ec5375, git archive copy) vs branch on the same e2e.sh: main's click on Alert exits 3 after 16 s, the alert stays open, page fields stay empty; main has no --dialog flag (exit 2 on E5). Branch closes and reports all four in E1. Main does not do better than the branch on any step (page fields in e2e-probe-summary.txt). | pass | `r5-verifier/e2e-main.txt` |
| integration t_abx.py | not-exercised | fix-wave-diff.txt: no browser-behaviour change since 05facac (only evidence commits), so r3-verifier/integration.txt covers this exact code; not re-run to keep port 9335 single-lane. |
| focus: no focus steal while a dialog is open/answered | not-exercised | screen-state.txt: frontmost bundleID com.apple.loginwindow (screen locked). |

Findings:
- **V5** (should-fix) Still open: no fix wave landed after r3 or r4 (fix-wave-diff.txt is empty for code/docs; branch HEAD 07f82f7 = r4 evidence commit). Reproduced again 1/1: one click handler opening 4 long confirms accepts 3, exits 3 after 15.9 s with the 4th left open, and the next snapshot exits 3 after 15.1 s. — e2e-branch.txt (=== E5: [exit 3] [15946ms], 3 dialog lines, probe answers long 1-3 only with openms 3776-4276; snapshot [exit 3] [15112ms]); fix-wave-diff.txt

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-11-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof (Done-when) re-run by reviewer", "focus: no focus steal while a dialog is open"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD (cd abx && uv run pytest -q): 150 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests since tests commit 80a526b: no removed or changed lines in abx/tests or stealth-check/t_abx.py | pass | `r1-review/test-diff.txt` |
| issue proof (Done-when) re-run by reviewer | not-exercised | Reviewer role, no browser run; raw proof read instead: ../r3-verifier/integration.txt lines 37-41 (alert/confirm dismiss/confirm accept/prompt accept PASS, open ms 1791/1534/1603/1221) and ../r5-verifier/e2e-branch.txt (E1 pass on unchanged code). |
| focus: no focus steal while a dialog is open | not-exercised | No integration run by reviewer; every earlier round recorded it not-exercised with a locked screen (../r3-verifier/screen-state.txt, ../r5-verifier/screen-state.txt). |

Findings:
- **R1** (should-fix) Confirms open V5 in the code: the dialog handler (human pause 0.7-4.3 s each, cli.py:175) is awaited inside `async with asyncio.timeout(timeout or self.timeout)` of whichever call is waiting, so the pauses of several dialogs opened by one act add up against that call's 15 s budget. About 4 long confirms (or about 11 short ones) from one click give exit 3 with the last dialog still open, which is the symptom #11 removes. Not a regression (main hangs on the first dialog), so should-fix, not blocking. — ../r3-verifier/e2e-out.txt (=== E5: [exit 3] [15974ms], 3 dialog lines, next snapshot exit 3); ../r5-verifier/e2e-branch.txt (=== E5, same on unchanged code)

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-11-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (frontmost restored, no focus steal)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red first: new R1 test fails on the unfixed code (TimeoutError), 1 failed 20 passed | pass | `rvf1-coder/red.txt` |
| unit suite after fix (cd abx && uv run pytest -q): 152 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests since tests commit 80a526b: only added lines (94 insertions in test_dialog.py), none removed or changed | pass | `rvf1-coder/test-diff.txt` |
| integration t_abx.py: 47 PASS; the 3 FAILs are all lock-forced NOT EXERCISED; all Issue #11 dialog rows PASS (open ms 1401-1912) | pass | `rvf1-coder/integration.txt` |
| focus checks (frontmost restored, no focus steal) | not-exercised | Screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt FAIL lines say NOT EXERCISED: screen locked |
| R1/V5 reproduction (r5 verifier e2e.sh, E5: one click opens 4 long confirms, --dialog accept) on fixed branch: exit 0 in 18735 ms, 4 of 4 dialog lines, probe log shows 4 answers, next snapshot exit 0 (was exit 3 after ~15.9 s with 3 of 4) | pass | `rvf1-coder/e2e-branch.txt` |
| issue proof E1 (alert, confirm dismiss, confirm accept, prompt accept) on fixed branch: all exit 0 with dialog lines | pass | `rvf1-coder/e2e-branch.txt` |

### rvf1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-11-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run on the fix wave's diff (E6 nag page, while(!confirm()), default dismiss): main exits 3 after 16224 ms with the hand-off message; branch never returns (killed by timeout 120 -> exit 124, no output, 71 dialogs dismissed)"], "not_exercised": ["focus checks (frontmost restored after launch / new-tab click, no focus steal)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at be3549d: 152 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: git diff 80a526b -- abx/tests stealth-check/t_abx.py has 0 removed/changed lines (94 added in test_dialog.py) | pass | `rvf1-verifier/test-diff.txt` |
| integration t_abx.py: 47 PASS, the 3 FAILs are all lock-forced NOT EXERCISED; all 5 Issue #11 dialog rows PASS | pass | `rvf1-verifier/integration.txt` |
| focus checks (frontmost restored after launch / new-tab click, no focus steal) | not-exercised | Screen locked: screen-state.txt = com.apple.loginwindow; integration.txt FAIL lines say NOT EXERCISED: screen locked |
| issue proof + R1 re-check: E1 alert/confirm dismiss/confirm accept/prompt accept all exit 0 with dialog lines; E5 one click opening 4 long confirms with --dialog accept exits 0 in 18248 ms, 4 of 4 dialog lines, probe log 4 answers r=true, next snapshot exit 0 (was exit 3 after ~15.9 s with 3 of 4). R1 is fixed. | pass | `rvf1-verifier/e2e-branch.txt` |
| main-vs-branch regression run on the fix wave's diff (E6 nag page, while(!confirm()), default dismiss): main exits 3 after 16224 ms with the hand-off message; branch never returns (killed by timeout 120 -> exit 124, no output, 71 dialogs dismissed) | fail | `rvf1-verifier/regression-E6.txt` |

Findings:
- **RV1** (blocking) The R1 fix removed the only upper bound on a CDP call that keeps receiving dialog events. Every handler run pushes the deadline back by its own duration, and a page that re-opens a dialog as soon as one is answered (e.g. `while (!confirm('Please confirm'))`, a common nag pattern, under the default --dialog dismiss) delivers the next Page.javascriptDialogOpening within milliseconds, so the recv wait never reaches the deadline. `abx click` then runs forever with no output: no exit 3 hand-off, the agent blocks indefinitely and the user's window keeps flashing dialogs. main (exit 3 after 16 s with 'page not responding … ask the user') and the pre-fix-wave branch 0580f7b (exit 3 after 16 s, 9 dialog lines) both do better on the same reproduction: severity rule (a). — e2e-branch.txt === E6: `$ abx click e6` -> `[exit 124] [120046ms]`, nag answers seen by the page: 71; e2e-main.txt === E6: `[exit 3] [16224ms]`; e2e-prefix.txt === E6: `[exit 3] [16369ms]`; page: www/nag.html; script: e2e.sh

### r2-review — code-reviewer round 2

gate: `{"gate": "fail", "stage": "issue-11-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof (Done-when) re-run by reviewer", "focus: no focus steal while a dialog is open"], "blocking": 1, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 11711fd (cd abx && uv run pytest -q): 152 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests since tests commit 80a526b: 94 lines added to test_dialog.py, 0 removed or changed in abx/tests or stealth-check/t_abx.py | pass | `r2-review/test-diff.txt` |
| issue proof (Done-when) re-run by reviewer | not-exercised | Reviewer role, no browser run. Raw proof read instead: ../rvf1-verifier/integration.txt (5 Issue #11 dialog rows PASS) and ../rvf1-verifier/e2e-branch.txt (E1 pass) at be3549d; code unchanged since (HEAD 11711fd adds evidence only). |
| focus: no focus steal while a dialog is open | not-exercised | No integration run by reviewer; every round so far recorded it not-exercised with a locked screen (../rvf1-verifier/screen-state.txt). |

Findings:
- **R5** (blocking) Confirms RV1 (still open; no fix wave since rvf1-verifier). `deadline += loop.time() - start` pushes the deadline back by every handler's pause with no upper bound, so a call that keeps receiving Page.javascriptDialogOpening never times out. A page that re-asks until OK (`while(!confirm())`) under the default --dialog dismiss makes `abx click` run forever with no output, where main exits 3 with the hand-off after ~16 s (severity rule a). Reproduced at unit level on HEAD: with timeout=1 s and 0.3 s handlers, CDP.send is still running at the 8 s outer guard after 26 dialogs; the same script against pre-fix-wave cdp.py (0580f7b) raises TimeoutError at 1.00 s. — rv1-unit-repro.txt (HEAD: 'TimeoutError after 8.00s, dialogs answered=26, raised_by=outer 8s guard'; 0580f7b: 'after 1.00s ... CDP.send own timeout'); repro_rv1.py; ../rvf1-verifier/e2e-branch.txt:69-71 (`abx click e6` -> [exit 124] [120046ms], 71 answers); ../rvf1-verifier/e2e-main.txt (=== E6, exit 3 after 16224 ms)

### c2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-11-review-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (frontmost restored after launch / new-tab click, no focus steal)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the rebased branch (base origin/main 2d5b140) with the fix (cd abx && uv run pytest -q): 406 passed, exit 0 | pass | `c2-coder/unit.txt` |
| red first: new test test_dialog_pauses_extend_a_call_at_most_to_twice_its_timeout fails on cdp.py without the cap (outer 5 s guard fires), passes with it | pass | `c2-coder/red.txt` |
| tests since the rebased tests commit f6fd543: added lines plus 2 changed lines (allowlist comment B11->B12; test_site_notes FakeCDP accepts Page.enable), recorded in DECISIONS.md for the verifier's ruling; no test removed | pass | `c2-coder/test-diff.txt` |
| integration t_abx.py on the rebased branch: 91 PASS, 0 FAIL, 3 NOT-EXERCISED (lock-forced focus checks), exit 0; all 5 Issue #11 dialog rows PASS on jsdialog.html, page-measured open ms 1288-1874 | pass | `c2-coder/integration.txt` |
| focus checks (frontmost restored after launch / new-tab click, no focus steal) | not-exercised | Screen locked: screen-state.txt = com.apple.loginwindow; integration.txt NOT-EXERCISED lines |
| issue proof E1 (alert, confirm dismiss, confirm accept, prompt accept) on the branch: all exit 0 with the dialog lines | pass | `c2-coder/e2e-branch.txt` |
| R1 regression E5 (one click opens 4 long confirms, --dialog accept): exit 0 in 18202 ms, 4 of 4 answered, next snapshot exit 0 | pass | `c2-coder/e2e-branch.txt` |
| main-vs-branch on R5/RV1 reproduction E6 (while(!confirm()) under default dismiss): branch exits 3 with the hand-off after 32671 ms listing 21 dismissed dialogs (was: never returns, exit 124 at 120 s); main exits 3 after 16280 ms with no dialog lines | pass | `c2-coder/regression-E6.txt` |

### c2-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-11-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (frontmost restored after launch / new-tab click, no focus steal)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD c9b2862 (cd abx && uv run pytest -q): 406 passed, exit 0 (includes the new test_dialog_pauses_extend_a_call_at_most_to_twice_its_timeout) | pass | `c2-verifier/unit.txt` |
| tests-untouched: since tests commit f6fd543 only 2 lines changed (allowlist comment B11->B12; test_site_notes FakeCDP also accepts Page.enable), 0 removed; rebased tests commit differs from original 80a526b only by page rename and ALL_CHECKS renumbering. All ruled accepted by this verifier in DECISIONS.md (#11, 'Verifier ruling on the rebase's test changes') | pass | `c2-verifier/test-diff.txt` |
| integration t_abx.py on HEAD c9b2862: rerun 91 PASS, 0 FAIL, 3 lock-forced NOT-EXERCISED, exit 0; all 5 Issue #11 dialog rows PASS. First run had 1 FAIL in the #34 wait-popup check (unrelated to dialogs; passed in the rerun and in c2-coder/integration.txt), see finding V4-2 | pass | `c2-verifier/integration-rerun.txt` |
| focus checks (frontmost restored after launch / new-tab click, no focus steal) | not-exercised | Screen locked: screen-state.txt = com.apple.loginwindow (both runs); integration.txt / integration-rerun.txt NOT-EXERCISED lines |
| issue proof (Done-when) E1 on branch: alert, confirm (default dismiss), confirm --dialog accept, prompt --dialog accept all exit 0 with dialog lines; page Result = 'alert closed', 'confirm false', 'confirm true', 'prompt "probe default"' | pass | `c2-verifier/e2e-branch.txt` |
| R5/RV1 re-check (fix wave's blocking finding): E6 while(!confirm()) under default dismiss now ends: exit 3 hand-off after 32444 ms with 21 dialog lines (was exit 124 at 120 s); next snapshot exit 3 (hand-off). Unit repro repro_rv1.py on HEAD: CDP.send's own TimeoutError after 2.12 s at timeout=1 s (was: still running at the 8 s guard) | pass | `c2-verifier/e2e-branch.txt` |
| R1 (=V5) still fixed under the new cap: E5 one click opening 4 long confirms with --dialog accept: exit 0 in 18514 ms, 4 of 4 accepted, probe openms 3735-4173, Result 'chain true,true,true,true', next snapshot exit 0 | pass | `c2-verifier/e2e-branch.txt` |
| main-vs-branch regression run, same script and pages (main 2d5b140): E1 main click exits 3 after 16331 ms with the dialog left open (the issue's symptom), branch exits 0; E5 main has no --dialog (exit 2); E6 main exit 3 after 16356 ms with no dialog lines, branch exit 3 after 32444 ms with 21 dialog lines. Main does not do better on any reproduction (E6 trade-off: see nit V4-1) | pass | `c2-verifier/regression-summary.txt` |

### r3-review — code-reviewer round 3

gate: `{"gate": "pass", "stage": "issue-11-review", "round": 3, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue proof (Done-when) re-run by reviewer", "focus: no focus steal while a dialog is open"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 596dac2 (cd abx && uv run pytest -q): 406 passed, exit 0 | pass | `r3-review/unit.txt` |
| tests-untouched since tests commit f6fd543: exactly 2 lines changed (test_allowlist.py comment B11->B12; test_site_notes.py FakeCDP also accepts Page.enable), both ruled accepted by the c2 verifier in DECISIONS.md ('Verifier ruling on the rebase's test changes'); everything else added | pass | `r3-review/test-diff.txt` |
| issue proof (Done-when) re-run by reviewer | not-exercised | Reviewer role, no browser run (not lane A). Raw proof read and confirmed instead: ../c2-verifier/e2e-branch.txt === E1 (alert/confirm/confirm accept/prompt accept, exit 0, page Result 'alert closed'/'confirm false'/'confirm true'/'prompt "probe default"') and ../c2-verifier/integration-rerun.txt:68-72 (5 dialog rows PASS, page-measured open 1011-1949 ms), :86 (probe no cdpNow/cdpEver, hits=0), :226 (91 PASS, 0 FAIL). Code unchanged since (596dac2 adds evidence only over c9b2862). |
| focus: no focus steal while a dialog is open | not-exercised | No integration run by reviewer; every round recorded it not-exercised with a locked screen (../c2-verifier/screen-state.txt = com.apple.loginwindow). |
