# #109 — point at the site notes file after an act lands on a host that has one

Closes #109

## What changed
- `abx/abx/cli.py` (+9 lines): `Run.act` calls `point_at_site_notes()` right after the `url=` line. If
  `skills/browser/sites/<host>.md` exists (`host = pace.domain_of(url)`, no leading `www.`) and the agent state's
  `site_notes` list does not yet hold that host, it prints `site notes: <path>` and records the host. No CDP call, no
  browser behaviour change.
- `skills/browser/SKILL.md` (act output lines, "Site notes") and `DESIGN-abx.md` document the line.
- Tests first: `abx/tests/test_site_notes.py` (commit 52c8d25, 110 added lines, 0 removed), untouched since.

## Proof
- Unit: 7 cases with a temp sites dir driving `Run.act` (`r1-coder/proof-tests.txt`, re-run by verifier and
  reviewer); full suite 241 passed (`r1-*/unit.txt`); rebased suite in `rebased-tests.txt`.
- End to end (verifier, real abx CLI, throwaway Chrome on port 9347, local pages only): pointer right after the url
  line on first landing, not repeated across separate CLI processes, shown for a host reached through a click that
  opened a new tab, never for a host without notes, never on snapshot (`r1-verifier/e2e-branch.txt`).
- Main vs branch: same 10-command sequence on main gives identical output minus the 2 `site notes:` lines
  (`r1-verifier/main-vs-branch.txt`). Probe page: no webdriver/CDP/untrusted-input tell on 42 loads.
- Gates: all three verdicts `pass` (`gates.txt`). Spot-checked by the gatekeeper: `r1-verifier/main-vs-branch.txt`
  (diff-exit=0, 0 vs 2 pointer lines), `r1-verifier/e2e-branch.txt`, `r1-review/unit.txt` (241 passed),
  `r1-review/tests-diff.txt` (0 removed test lines).

## Unproven / not-exercised
- `stealth-check/t_abx.py` not run (another lane owned its ports); replaced by the separate-port e2e run.
- Focus/frontmost checks not exercised: screen locked (`r1-verifier/screen-state.txt` = com.apple.loginwindow). The
  diff adds an output line in `Run.act` after `chrome.restore_front`; it does not change launch or focus logic.

## Test-change ruling
None needed: test diff vs main is additions only.

## Deferred
Nits V1, V2/C1, RV1, RV2 → #119 (Follow-up to #109). Merged before any loop cap with only nits open.

## Decisions made without you
- The pointer prints only after acts (open click type press scroll back), not snapshot/text/wait, per the issue.
- The told-hosts list resets when abx opens a new window (documented in SKILL.md), rather than adding code to keep it.
- Merged with nits open and integration/focus checks not exercised; recorded in `DECISIONS.md`.

## Tables
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration run stealth-check/t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run of the new tests before the code (tests commit 52c8d25) | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q): 241 passed | pass | `r1-coder/unit.txt` |
| tests untouched since tests commit (git diff 52c8d25 -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-coder/tests-diff.txt` |
| issue proof: unit test with a temp sites dir driving Run.act (7 cases) | pass | `r1-coder/proof-tests.txt` |
| issue proof against the shipped skills/browser/sites folder (fake Chrome): pointed once for www.baylandsgolflinks.com, not again, not for a host without notes | pass | `r1-coder/proof-shipped-sites.txt` |
| integration run stealth-check/t_abx.py | not-exercised | Lane A owns the integration ports in this loop (orchestrator brief); the change adds a stdout line after the url line and no browser behaviour or CDP call. Screen was also locked: screen-state.txt (com.apple.loginwindow). |
| main-vs-branch regression run | not-exercised | Verifier's job; the coder ran only the unit suite (unit.txt). |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite re-run by the verifier (cd abx && uv run pytest -q): 241 passed | pass | `r1-verifier/unit.txt` |
| tests untouched since tests commit 52c8d25, and vs origin/main only added test lines (110 added, 0 removed/changed) -> no DECISIONS.md ruling needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof (unit): tests/test_site_notes.py 7 cases + CDP allowlist tests, re-run by the verifier | pass | `r1-verifier/proof-tests.txt` |
| issue proof end to end: real abx CLI on a throwaway Chrome (port 9347, scratch profile) against local pages on 127.0.0.1:8789 with temp notes files 127.0.0.1.md/localhost.md: pointer printed right after the url line on first landing (open), not on later acts on the same host (open, back), not for a host without notes, printed for a second host reached via a click that opened a new tab, not again after, never on snapshot; told hosts persisted in the agent state file across separate CLI processes | pass | `r1-verifier/e2e-branch.txt` |
| main-vs-branch regression run: same 10-command sequence on origin/main ecb0f2d (git archive, port 9348): output identical once the 2 site-notes lines are removed; main prints none | pass | `r1-verifier/main-vs-branch.txt` |
| no new automation tell: change adds no CDP call (diff grep) and the probe page logged webdriver=false, cdpEver=false, untrustedInput=false on all 42 page loads of both runs | pass | `r1-verifier/cdp-diff.txt` |
| integration run stealth-check/t_abx.py | not-exercised | Lane A owns its ports (9335/8771, live during this round per brief); replaced by the separate-port real-Chrome run e2e-branch.txt. Focus/frontmost behaviour also not exercised: screen locked (screen-state.txt, screen-state-e2e.txt = com.apple.loginwindow); the change touches no focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "integration run stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite re-run by the reviewer on the PR head (branch == origin/main ecb0f2d + 3 commits): 241 passed | pass | `r1-review/unit.txt` |
| tests untouched since tests commit 52c8d25; vs origin/main only added test lines (110 added, 0 removed) | pass | `r1-review/tests-diff.txt` |
| issue proof: test_site_notes.py (7 cases, temp sites dir driving Run.act) + CDP allowlist tests, re-run by the reviewer; end-to-end proof read in ../r1-verifier/e2e-branch.txt (pointer right after the url line on first landing, not repeated across CLI processes, shown for a click-opened new tab, never on snapshot) | pass | `r1-review/proof-tests.txt` |
| no CDP call added by the diff (grep of added lines in abx/abx) | pass | `r1-review/cdp-diff.txt` |
| main-vs-branch regression run | not-exercised | Reviewer reads the diff; the verifier's run ../r1-verifier/main-vs-branch.txt (identical output apart from the 2 site-notes lines) was read, not re-run. |
| integration run stealth-check/t_abx.py | not-exercised | Lane A owns its ports this loop (brief: unit tests only). Change adds one stdout line, no browser behaviour. |
