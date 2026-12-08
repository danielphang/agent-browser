# #282 report: refs bind to the document a snapshot read, not to its URL

## What changed
- `snapshot` saves the page document's identity (`performance.timeOrigin`, the `DOC_JS` value `act` already reads),
  read before its AX tree, and the same for each out-of-process frame: agent state
  `snapshot: {targetId, doc, frames: [{frame, owner, parent, oopif, doc}]}`. The saved `url` is gone.
- `check_ref` refuses a ref once the tab reads another document, or none; `frame_tab` does the same for each
  out-of-process frame on a frame ref's way to its node (`abx/abx/cli.py`, fix commit `6ec5c9af`). In-process frames
  are not bound themselves: their nodes are numbered in the parent's process, and reading one before its AX tree would
  run script in an in-process vendor frame (TELLS B13).
- Docs: `skills/browser/SKILL.md` (what stales a ref, what keeps it), `DESIGN-abx.md`, `DECISIONS.md`. No CDP method,
  flag, allowlist or tell change.
- Tests first: `1b72c51b` (`abx/tests/test_stale_ref.py`, three `t_abx.py` checks on `stealth-check/www/rows.html`,
  `booking.html`, `step.html`), then `5d1719ff` (one added test, additions only).

## Proof (Done-when)
| claim | evidence |
|---|---|
| Fake Chrome that renumbers nodes per process: old page and frame refs are refused with `stale ref, run snapshot` and no input (click, hover, type); main presses the node | `r1-coder/red.txt` (main: 9 behaviour tests red), `r1-coder/unit.txt` (718 passed) |
| Each part of the fix is pinned: five mutants, each killed by its intended test | `r1-coder/mutants.txt` |
| Real Chrome, local `*.localhost` pages: main presses `Cancel 8:10 AM` for the old `Cancel 9:20 AM` ref and step 2's `Pay $450 now` for step 1's `Help`, printing ok; the branch refuses both and the pages show nothing clicked | `r1-coder/repro-main.txt`, `r1-coder/repro-branch.txt` |
| A ref taken before a replaceState-only click still clicks (main refuses it); a back/forward-cache `back` keeps refs (both) | same two files |
| `t_abx.py` checks 187-189 PASS; whole run 189 PASS, 0 FAIL, 5 not exercised (`cli.py` unchanged since 08:34, before the run started at 08:37) | `r1-coder/integration.txt` |

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`). The diff does not touch launch or focus code.
- Seven existing test lines changed inside the tests commit await the r1 verifier's ruling (`DECISIONS.md`, #282).
- Residual, as on main: the page identity is checked before the act's pacing wait (r1-coder C3, inferred).

## Decisions made without you
- `performance.timeOrigin` as the document identity; read before the AX tree; unknown identity refuses; older agent
  state refuses once; in-process frames unbound (`DECISIONS.md`, #282 entry).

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
