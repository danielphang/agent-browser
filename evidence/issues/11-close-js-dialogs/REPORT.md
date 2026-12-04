Closes #11

# #11: close JS dialogs (alert/confirm/prompt) instead of handing off

**Status: left open as a draft, not merged.** The round-3 verifier gate is `fail` (check E5, finding V5, should-fix),
and round 3 was the loop cap. The reviewer stage did not run. All gates are in `gates.txt`. Path:
`evidence/issues/11-close-js-dialogs/` (all files below are relative to it).

## What changed
- `abx/abx/cdp.py`: event handlers (`CDP.handlers`) now run while a call waits for its reply. A new `post()` sends a
  message without waiting for a reply. The click's `mouseReleased` gets no reply until the dialog is closed, so the
  handler has to answer the dialog while that call is still waiting.
- `abx/abx/cli.py`: act commands (`open click type press scroll back`) send `Page.enable` along with focus emulation.
  `Run.on_dialog` waits `human.dialog_ms` (0.7–4.3 s), then answers according to `--dialog accept|dismiss` (default
  dismiss; accepting a prompt returns its default text). It prints `dialog: <type> "<text>" -> accepted|dismissed`.
  Several dialogs are printed in the order they opened (r2). `Run.close()` clears the handlers before calling
  `Target.getTargets`, so a dialog that opens after the act ends is not answered without being reported. It stays
  open, and the next command hands off with exit 3 (r3).
- Allowlist: `Page.enable`, `Page.handleJavaScriptDialog` and the event `Page.javascriptDialogOpening`. These are
  recorded in DECISIONS.md and TELLS.md (B11).
- Docs: `skills/browser/SKILL.md` gets a JS dialogs section, the `dialog:` output line, and updated exit-3 wording that
  says a new tab's load-time dialog is a hand-off. README, DESIGN-abx.md and abx/tests/CONTRACT.md are updated too.
- Tests: `abx/tests/test_dialog.py` (new), allowlist entries, and 5 dialog checks in `stealth-check/t_abx.py` with
  `stealth-check/www/dialog.html`.

## Proof
| check | result | evidence file |
|---|---|---|
| Spike: `handleJavaScriptDialog` fails without `Page.enable` | `No dialog is showing` | `r1-coder/spike1-new-session.txt` |
| Spike: only a session that had `Page.enable` on before the dialog opened can close it | confirmed | `r1-coder/spike2-enable-first.txt` |
| Tests first, red | 16 failed | `r1-coder/red.txt` |
| Unit suite (r3) | 150 passed, exit 0 | `r3-verifier/unit.txt` |
| Tests since tests commit 80a526b | additions only (r3's `test_close_does_not_answer_a_late_dialog`) | `r3-verifier/test-diff.txt` |
| r3's new test is red without the fix | 1 failed | `r3-verifier/red-without-fix.txt` |
| Integration: alert / confirm dismissed / confirm accepted / prompt accepted | PASS; page shows `alert closed` / `confirm false` / `confirm true` / `prompt "probe default"` | `r3-verifier/integration.txt` (lines 37-40) |
| Time each dialog stayed open, measured by the page | 1791, 1534, 1603, 1221 ms (≥ 500) | `r3-verifier/integration.txt` (line 41) |
| Probe: webdriver/cdpNow/cdpEver/untrusted/hidden input | 0 hits in 75 lines | `r3-verifier/e2e-probe-summary.txt` |
| e2e E1: alert/confirm/prompt closed with the chosen answer, throwaway Chrome, local pages | pass | `r3-verifier/e2e-probe-summary.txt` |
| e2e E2: a dialog that opens after the act ends is not answered without being reported (r2 V3) | pass | `r3-verifier/e2e-out.txt` |
| e2e E3: `back` with "Leave site?" dismissed stays on the page; with accept it goes back (r2 V4 doc) | pass | `r3-verifier/e2e-out.txt` |
| e2e E4: 4 short synchronous confirms from one click | all reported and accepted | `r3-verifier/e2e-out.txt` |
| **e2e E5: 4 long (100+ char) synchronous confirms from one click** | **FAIL**: exit 3 after 15974 ms, 3 accepted, the 4th left open, the next `snapshot` exits 3 | `r3-verifier/e2e-out.txt` (lines 164-186) |
| r1 e2e: unicode, 400-char message, chained dialogs, type/press triggers, onload alert during `open`, iframes | pass | `r1-verifier/e2e-out.txt` |

## Unproven / not-exercised
- **Focus**: the checks for no focus steal while a dialog is open or being answered were not exercised in any round,
  because the screen was locked (`r3-verifier/screen-state.txt`; the 3 focus checks are marked NOT EXERCISED in
  `r3-verifier/integration.txt`).
- **Real sites**: none were used (none are allowed in this loop).
- No reviewer stage ran, so there is no independent code review.

## Open findings (why this is not merged)
- **V5 (should-fix, reproduced 1/1)**: `cdp.py` `CDP.send` awaits the dialog handler inside the call's
  `asyncio.timeout`. Each dialog's human pause counts against the 15 s timeout of the call that is waiting. One click
  handler that opens about 4 long confirms (or about 11 short ones) back to back runs past that timeout, and the
  issue's symptom returns: exit 3 with a dialog left open. Suggested fix from the verifier: don't count handler time
  against the waiting call, for example `t.reschedule(t.when() + elapsed)`, or measure the deadline only around
  `ws.recv()`. The r1 coder's nit C2 described the same root cause. Evidence: `r3-verifier/e2e-out.txt` (=== E5),
  `r3-verifier/www/sync.html`.
- **V6 (nit)**: a dialog answered during the challenge check is printed after the `url=` line.
  Evidence: `r3-verifier/e2e-out.txt` (=== E2-dismiss).

## Deferred (filed separately)
- **V1 (r1)**: a dialog shown by a **new tab** while it loads is not closed. `adopt_new_tab` sends `Page.enable` too
  late. main behaves the same, so this is not a regression. SKILL.md documents it as a hand-off. Evidence:
  `r1-verifier/e2e-out.txt` (=== V8), `r1-verifier/e2e2-out.txt` (=== V8-main).

## Decisions made without the user
- **No `abx dialog accept|dismiss` command** (the issue text asked for one). A new process cannot close a dialog it
  did not see open, as the spikes show. Every act command takes a `--dialog accept|dismiss` flag instead
  (DECISIONS.md).
- **Default is dismiss (Cancel)**, the conservative answer, because OK may commit something.
- **Two new CDP methods** (`Page.enable`, `Page.handleJavaScriptDialog`), on act sessions only. The possible tell is
  recorded as TELLS B11. The probe shows no cdpNow/cdpEver.
- **The tests commit was amended before push** to add the event name `Page.javascriptDialogOpening` to the allowlist
  (disclosed in DECISIONS.md). r3 added one test; no test was removed or changed.
- **Not merged and left as a draft** because the verifier gate failed at the loop cap. V5 is should-fix, not
  blocking, so the PR is not abandoned.
