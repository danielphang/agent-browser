# #235: a page still loading from a slow site is not handed off as hung

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
`Page.enable`, the AX tree, layout, hit tests) until the new page commits. It answers browser-side calls (history,
input, a screenshot) at once (`r1-coder/repro/spike_held.txt`, `spike_calls.txt`, `spike_order.txt`,
`spike_sequence.txt`). So a held read raised `TimeoutError` after 15 s, and `Run.main` took every `TimeoutError` for
a dialog or a hung page. A dialog (alone, during a pending navigation, or re-asked forever) also stops the screenshot,
which is what tells the two apart.

**What changed** (commits `603b1331`, `3a1281e3`, `a9b7c62f`, fix wave `b9757c43`; tests `b6c6578e`, `23c6eab0`,
`8a0ecce0`, `6f03fdfb`).
- `Tab.send` judges a call that timed out once, where it timed out, by one `Page.captureScreenshot` (1 s) of the
  page, and raises the verdict as the exception's type: `Loading` (Chrome sends one), `Crashed` (refused at once) or
  a plain `TimeoutError` (none: held). `Tab.crashed` is gone. Only a call on the page's own session can be `Loading`.
- `Tab.read` rides `Loading` out like a navigation's failed read, so `back`, `click` and `wait` no longer exit 3.
- `Run.main` maps the type and sends no screenshot of its own: `Loading` is exit 1 `error: the page is still loading
  (the site has not answered yet) — run abx snapshot in a moment` (`open` past its 30 s, `snapshot` while a page is
  on its way), `Crashed` #289's exit 1, any other `TimeoutError` exit 3.
- Fix wave 1 (R235-1): r1 judged one unanswered call up to three times (`Tab.send`, then `act` for `open`, then
  `Run.main`), 1 s each. Now once: a dialog-held `open` sends 1 screenshot where main sends 2 and r1 sent 3, with
  the same exit codes and lines (`rvf1-coder/probe-count.txt`).
- `wait` reads no frames, and takes no error screenshot, while the page itself can't be read, so it ends within one
  held read of `--timeout` (75.5 s → 15.2 s for `--timeout 5` on a site that never answers).
- `open` goes on in a tab that is still loading, as in a crashed one (#289), so an agent can leave a site that never
  answers. A tab a JS dialog holds still sends nothing and hands off.
- SKILL.md (errors, `open`, `wait`, `url=?`), DESIGN-abx.md, DECISIONS.md. No new CDP method; TELLS.md unchanged.

**Proof** (main `ec78c30a` vs branch, real CLI, local pages; `r1-coder/main-vs-branch.txt`):

| step | main | branch |
|---|---|---|
| `click` a link to a page answering after 17 s | exit 3, 16.4 s | exit 0, 18.2 s, url=/slow17 |
| `back` to it after a cookie made Chrome fetch it again (Done-when) | exit 3, 15.6 s | exit 0, 17.2 s, `settle: timeout`, url=/slow17 |
| `click` a link to a page answering after 35 s | exit 3, 16.0 s | exit 0, 35.6 s, `url=?` |
| `open` a page answering after 33 s (fresh window) | exit 3, 33.1 s | exit 1 `still loading`, 33.0 s |
| `wait --text` for that page's text | exit 0 | exit 0 |
| `wait --timeout 5` while a site never answers | exit 3, 15.2 s | exit 1 timeout, 15.2 s |
| `open` another page while a site never answers | exit 3, 15.3 s | exit 0, 31.4 s, url=/start |
| control: `wait` while a page's own alert is up | exit 3, 20.2 s | exit 3, 20.9 s |

Integration at `a9b7c62f`: 219 PASS, 0 FAIL, 5 not exercised (`r1-coder/integration.txt`). New checks 216-219 pass;
check 213 (an alert during `wait` still hands off) passes.

**Unproven / not exercised.** The 5 focus and frontmost checks: the screen was locked (`r1-coder/screen-state.txt`).
Calls on an out-of-process iframe's own session keep main's behaviour (Chrome refuses a screenshot there). #331's
exit 3 on a slow attachment is likely gone (inferred, not run); its missing `download:` line is untouched.

**Decisions made without you** (DECISIONS.md, #235 entry): only a call on the page's session can be `Loading`; a call still
held at its timeout is exit 1, not `url=?` and exit 0; `open` leaves a loading tab; `wait` skips frames and the error
screenshot while the page can't be read.

**Open nits** (r1 coder, proposed as follow-ups): C235-1, a held call costs a whole 15 s before abx knows; C235-2,
`back` while a page is still loading exits 1 after about 30 s (inferred).

## Verdicts

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (5)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at a9b7c62f: 772 passed | pass | `r1-coder/pytest.txt` |
| tests red before the fix: tests commit b6c6578e on main's code, 5 of the 6 new unit tests fail with exit 3 `page not responding` (back, click, wait found, wait timeout, snapshot while loading); the dialog guard passes, as on main | pass | `r1-coder/red.txt` |
| wait timing test red before its fix: 23c6eab0 on 603b1331, `wait --timeout 0` on a held page took 5.9 s against a 2.5 s bound | pass | `r1-coder/red-wait.txt` |
| open-while-loading test red before its fix: 8a0ecce0 on 3a1281e3, `open` of another URL exits 1 `the page is still loading` | pass | `r1-coder/red-open.txt` |
| issue proof (unit) at a9b7c62f: the 8 tests in test_slow_page.py and the 6 in test_hung_page.py (#185's hand-off test among them) pass | pass | `r1-coder/green.txt` |
| integration run at a9b7c62f: 219 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof Done-when (integration checks 216, 217): `click` to a page answering after 17 s exits 0 in 18.1 s with url=/slow17; `click` the cookie-setting next page, then `back` exits 0 in 17.2 s with `settle: timeout` and url=/slow17, and the server saw /slow17 twice | pass | `r1-coder/integration.txt` |
| comment widening (integration checks 218, 219): `open` of a page answering after 33 s exits 1 `the page is still loading` at 30.3 s and `wait --text` then exits 0; `open` of another page leaves a never-answering one, exit 0 with its url= | pass | `r1-coder/integration.txt` |
| a JS dialog still hands off: integration check 213 (an alert the page opens while `wait` reads: wait and the next open exit 3) | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (5) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt); t_abx records them as NOT-EXERCISED |
| tests untouched after the tests commit: b6c6578e..a9b7c62f adds 36 + 44 test lines and removes none; only the three tests commits touch abx/tests or t_abx.py | pass | `r1-coder/tests-diff.txt` |
| main-vs-branch regression run through the real CLI (main ec78c30a): main exits 3 on every slow-page step; the branch exits 0 for click and back, 1 `still loading` for open past 30 s, wait gets the page, open leaves a never-answering site; the dialog control exits 3 on both | pass | `r1-coder/main-vs-branch.txt` |
