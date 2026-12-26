# #149: the wait-popup check (#34) fails when Chrome blocks the page's late popup

**Goal.** The `t_abx.py` check "tab the page opened during wait --text is adopted by the next command" passes or
fails on abx's tab adoption alone. Today it also depends on whether Chrome lets the page's `window.open` through.

**Cause, measured before any change** (`r1-coder/exp-*.txt`, screen locked):

- After `click` returns, the agent window is hidden, and Chrome runs the page's timers on one-second ticks. The 4 s
  popup timer fired 4.56 to 4.85 s after the click in 9 runs.
- Chrome's user activation from the click ended about 5 s after it: still active at 4.85 s, gone from 5.49 s.
- A `window.open` after that is blocked. At 6 s it was blocked in 3 of 3 runs (`opened: false`), and the check
  failed the way the issue reports it.

**Change.** The throwaway profile allows popups on the probe origin, and the page opens its tab 6 s after the click,
after the activation has ended. The page's tab then opens in every run, however late the hidden page's timer fires.
If the profile setting ever stops working, the check fails in every run.
The check's detail line also says whether the page's tab opened at all.

**Out of scope.** abx code; the other flaky checks (#340); `wait --text` reading another tab (#130); the focus
measurement of this popup (step 14, INFO).

**Done when / proof.**

1. Red: on the tests commit (tab at 6 s, no profile setting), `check_wait_popup` fails in every run, with the detail
   showing the page's tab never opened.
2. Green: with the profile setting, `check_wait_popup` passes in every run of a repeat set on a locked screen.
3. A full `t_abx.py` run on the branch passes this check, and no other check fails that also passes on main.
4. The unit suite is green; the tests-untouched diff is saved.

**Tier.** Small: test harness and one probe page, no abx code.
