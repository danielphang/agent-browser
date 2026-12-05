Closes #107

# #107 — snapshot --find TEXT

## What changed
- `abx snapshot --find TEXT` prints only the outline lines whose role or name contains TEXT (any case). Each match
  keeps its ancestor lines and the header. Refs, `-> url` and indentation are the same as in the full outline. The
  snapshot state is still saved, so the printed refs work for `click`/`type`. No match prints
  `(nothing matches "TEXT")`. `--max` still caps the filtered output, and `--find` combines with `--all`.
- `format_snapshot(..., find=None)` in abx/abx/page.py, plus one argparse flag in abx/abx/cli.py. No CDP change and
  no change to the default outline.
- Docs: skills/browser/SKILL.md, the README.md command table and the baylandsgolflinks.com site note now say
  `--find "close modal"` where they said `--max 60000`.

## Proof
- End to end in a throwaway Chrome against the local probe page (`r1-verifier/transcript-branch.txt`):
  `snapshot --max 300` cuts off before "Far button". `snapshot --max 300 --find far` prints the header and
  `button "Far button" [e36]`. `click e36` then works (`far clicked`), so a ref from `--find` is valid. Matching is
  case-insensitive on name (`FAR BUTTON`) and on role (`BUTTON`), and the no-match note prints.
- Ancestors and indentation: a 42000-case fuzz against a brute-force oracle found 0 mismatches
  (`r1-verifier/fuzz.txt`), on top of the unit tests.
- Main vs branch on the same reproduction: every non-find command gives the same output (`r1-verifier/regression-diff.txt`).
  The probe shows no tells on either (`r1-verifier/tells-summary.txt`).
- The unit suite passes on the final branch (based on current origin/main): 234 passed (`rebased-tests.txt`).
  The tests commit d595cc6 only adds lines (87 added, 0 removed), and no test changed after it, so no ruling was needed.
- Gates: coder, verifier and reviewer all pass (`gates.txt`).

## Unproven / not-exercised
- Focus/frontmost checks: the screen was locked (`r1-verifier/screen-state.txt`, com.apple.loginwindow). The diff
  does not touch launch or focus code.
- `stealth-check/t_abx.py`: not run, because that lane is reserved for another worker. The verifier's own e2e on
  ports 9341/8791 stands in for it.
- Ancestor lines on a real-Chrome page: none of the local pages has a nested outline. Unit tests and the fuzz cover
  this case.

## Deferred
- #117 (Follow-up to #107): V1/R3 DESIGN-abx.md:75 does not list `--find`; V2 empty `--find ""` prints everything;
  R2 the no-match note could hint at `--all`; R1 the sentinel row in page.py:84. All are nits.
- #116: `text <eN>`, the optional subtree-text part of the issue (coder finding C1).

## Decisions made without you
- Left out `text <eN>` to keep this a pure formatting change and filed it as #116.
- Matching uses role and name only (not refs or URLs), so `--find e44` and `--find example.com` do not match
  unrelated lines.
- Merged with only nits and not-exercised items open, before any loop cap, and deferred them to #117
  (DECISIONS.md, "snapshot --find").

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-107-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: 9 new tests fail before implementation (format_snapshot has no find=; argparse rejects --find) | pass | `r1-coder/red.txt` |
| unit suite green after implementation (234 passed) | pass | `r1-coder/unit.txt` |
| no test file changed after the tests commit d595cc6 (empty diff) | pass | `r1-coder/tests-diff.txt` |
| issue proof: --find on a 74949-char outline returns the one match (67 chars) with its ref; ancestors kept; no-match note; help text | pass | `r1-coder/proof.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A. The change is output formatting only: no CDP call added or changed, cmd_snapshot still calls Accessibility.getFullAXTree and saves the snapshot state before formatting (covered by test_cli_snapshot_find_filters_and_saves_snapshot_state). |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-107-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["issue proof: ancestor lines in a real-Chrome outline", "focus/frontmost checks", "integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch cb79f23 re-run by verifier: 234 passed | pass | `r1-verifier/unit.txt` |
| tests untouched after tests commit d595cc6 (git diff d595cc6 HEAD -- abx/tests stealth-check/t_abx.py is empty); tests commit only adds lines, so no DECISIONS.md ruling needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof, end to end in a real throwaway Chrome on the local probe page: `snapshot --max 300` truncates before Far button; `snapshot --max 300 --find far` prints header + `button "Far button" [e36]`; `click e36` then `text` shows `far clicked` (ref from --find valid); case-insensitive name (`FAR BUTTON`) and role (`BUTTON`) matching; no-match note; --all combination | pass | `r1-verifier/transcript-branch.txt` |
| issue proof: ancestor lines kept and indentation unchanged — 42000 fuzzed AX trees vs brute-force oracle, 0 mismatches (plus unit tests) | pass | `r1-verifier/fuzz.txt` |
| issue proof: ancestor lines in a real-Chrome outline | not-exercised | The only local pages (stealth-check/www/) produce a flat outline (no nested kept nodes), and adding a page is outside a verifier's evidence-only commit; covered by unit tests and fuzz.txt instead. |
| main-vs-branch regression run of the same reproduction: non-find output identical (snapshot, --all, --max 300, click, text); only diffs are the new flag (exit 2 on main) and a probe.js-rebuilt text node ref | pass | `r1-verifier/regression-diff.txt` |
| no new automation tell: probe rows webdriver/cdpEver/cdpNow/untrustedInput/legacyEver all false on both main and branch; diff adds no CDP call | pass | `r1-verifier/tells-summary.txt` |
| focus/frontmost checks | not-exercised | screen-state.txt: frontmost was com.apple.loginwindow (screen locked) before every run. |
| integration stealth-check/t_abx.py | not-exercised | The brief reserves t_abx.py (fixed ports 9335/8771) for lane A; replaced here by e2e.sh on 9341/8791 (transcript-branch.txt). |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-107-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on cb6c047 re-run by reviewer: 234 passed | pass | `r1-review/unit.txt` |
| tests untouched after tests commit d595cc6 (empty diff); tests commit adds 87 lines, removes 0, so no ruling needed; no CDP call added or changed in abx/abx (only grep hit is an unchanged context line) | pass | `r1-review/tests-diff-and-cdp.txt` |
| issue proof (reviewed the verifier's raw run): `snapshot --max 300 --find far` prints only `button "Far button" [e36]` past the cap, and `click e36` then shows `far clicked` | pass | `r1-review/../r1-verifier/transcript-branch.txt` |
| integration stealth-check/t_abx.py | not-exercised | The brief reserves t_abx.py for lane A; a reviewer runs unit tests only. The verifier's e2e on its own ports is ../r1-verifier/transcript-branch.txt. |

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
