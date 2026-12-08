# #284 REPORT: a "Leave site?" an act raises hands off with exit 3, never ok

## What changed

On main, a "Leave site?" that an act's navigation raised was answered Stay (Cancel) and the act went on as if
nothing happened: `abx back` printed `ok` on the page it never left, `abx open` exited 1 `navigation failed:
net::ERR_ABORTED`, and both added `(to answer OK instead, rerun with --dialog accept)`, which drops the user's
unsaved input without asking (`r1-coder/main-vs-branch.txt`, main half).

Now `Run.on_dialog` (`abx/abx/cli.py`) still answers Stay after the same human pause, then ends the act with exit 3:

```
error: this page asks before leaving ("Leave site?") and abx stayed on it — ask the user whether to leave (changes made there may not be saved), then continue
dialog: beforeunload "" -> dismissed
screenshot: …
```

It covers every act: `back` through history, `open`, a link `click`, a `press Enter` that submits
(`r1-coder/repro-click-key-branch.txt`). `--dialog accept` still leaves, as on main. No new CDP method or call.
SKILL.md lists the case under exit 3 and tells the agent to ask the user and to use `--dialog accept` only on their
word; DESIGN-abx.md and DECISIONS.md record the behaviour.

## Decisions made without you

- **Stay then hand off, rather than leaving Chrome's dialog up as the close path does.** A spike of the latter
  (`r1-coder/spike-option-leave-open.txt`) left the tab blocked: every later command times out until someone clicks
  in the agent window, a user on another device cannot answer, and `/json/list` already reports the `open` target's
  URL. DECISIONS.md "A "Leave site?" an act raises is answered Stay and handed to the user". Undo: revert the squash
  commit.
- The close path (`back` closing an adopted tab, #106) is unchanged and still leaves the dialog up. Unifying it needs
  `Page.enable` on the closing tab (TELLS B11); proposed as a new issue (finding C284-1).

## Unproven or not exercised

- The five focus/frontmost checks of `t_abx.py`: the screen was locked for the whole run
  (`r1-coder/screen-state-integration.txt`). This change touches no launch or focus code.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-284-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch frontmost restored, no focus steal, 3x frontmost restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 35f8ac9a adds abx/tests/test_leave_site.py and t_abx.py checks 192/193 only; at main's code the two hand-off cases fail for the issue's reason (back exit 0 `ok` + accept hint; open exit 1 `navigation failed: net::ERR_ABORTED` + accept hint), the two --dialog accept guards pass: 2 failed, 726 passed | pass | `r1-coder/red.txt` |
| full unit suite at the fix commit 35d18cd1 (cd abx && uv run pytest -q): 728 passed, exit 0 | pass | `r1-coder/unit.txt` |
| tests-untouched diff: git diff 35f8ac9a -- abx/tests stealth-check/t_abx.py at 35d18cd1 is empty; the tests commit itself only adds lines (122 + 26, 0 removed: tests-commit.txt) | pass | `r1-coder/tests-untouched.txt` |
| issue's Done-when, integration t_abx.py at 35d18cd1: check 192 (back) and 193 (open page2.html) in the ls agent's own window after open page2, open leaveguard, click Arm: each exit 3, line 1 `this page asks before leaving ("Leave site?") and abx stayed on it ...`, no `ok`, `dialog: beforeunload "" -> dismissed` with no hint, next snapshot header `.../leaveguard.html · Leave guard` | pass | `r1-coder/integration.txt` |
| existing close-path checks 77/78 (#106) still pass in the same run: closing an adopted tab runs beforeunload; a tab kept by "Leave site?" exits 3 with the unchanged close-path message, guard tab left | pass | `r1-coder/integration.txt` |
| integration t_abx.py at 35d18cd1, all checks: 193 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| focus/frontmost checks of t_abx.py (launch frontmost restored, no focus steal, 3x frontmost restored after new-tab click) | not-exercised | screen locked (com.apple.loginwindow frontmost) for the whole run: screen-state-integration.txt; t_abx.py reports them NOT-EXERCISED |
| main-vs-branch on the issue's scenario (repro.py, real throwaway Chrome, local pages): back main exit 0 `ok` + hint -> branch exit 3 hand-off; open main exit 1 `navigation failed` + hint -> branch exit 3 hand-off; both keep leaveguard.html (/json/list, last committed entry, renderer answers); back --dialog accept identical on both (exit 0, lands on page2.html) | pass | `r1-coder/main-vs-branch.txt` |
| generic act path: on a guarded scratch page, `press Enter` that submits a form and `click` on a link each exit 3 with the hand-off, the page and the typed `draft` kept (supports SKILL.md's 'a click or a key') | pass | `r1-coder/repro-click-key-branch.txt` |
