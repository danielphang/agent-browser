Closes #14

# Issue #14: navigation-header parity (TELLS B8): `abx open` vs a clicked link vs a typed URL

**Outcome:** proven on the local probe. `abx open` (CDP `Page.navigate`, `transitionType=typed`) sends the Fetch
Metadata profile of a user-typed URL on Chrome 158: `Sec-Fetch-Site: none`, `-Mode: navigate`, `-Dest: document`,
`-User: ?1`, `Upgrade-Insecure-Requests: 1`, and no `Referer`. Its header names and order match a link click apart
from `Referer`. abx's behaviour did not need to change; the PR adds the measurement, gates on it and pins
`transitionType=typed`.

**Scope:** this covers legs (a) `abx open` and (b) `abx click` on a link. Leg (c), the same URL typed by hand, is out
of scope. #60 tracked it and the loop-3 triage closed it, because a capture by hand needs a person at an unlocked
screen and could not change abx. The reference for "typed URL" is the Fetch Metadata spec's user-typed profile.

## What changed
- `stealth-check/server.py`: an optional 4th argument logs every GET's request headers, in the order sent, to JSONL.
- `stealth-check/t_abx.py`: three new gating "nav headers" checks (`ALL_CHECKS[99..101]`):
  - `open` sends the typed-URL profile.
  - Same-tab and `target=_blank` link clicks send the link profile, with `same-origin` and a `Referer` set to the page clicked on.
  - `open` and click send the same header names in the same order, apart from `Referer`.

  The raw headers are also printed as INFO lines.
- `stealth-check/www/page2.html`: a same-tab link back to the probe page.
- `abx/tests/test_nav_headers.py`: `open` navigates with `transitionType=typed` (a `link` mutant fails).
- `abx/abx/cli.py`: one comment line in `cmd_open`. `transitionType=typed` is load-bearing, because `link`/`address_bar`
  drop `Sec-Fetch-User`. No CDP method was added or removed, and the allowlist is unchanged.
- `skills/browser/SKILL.md`: "Click links, don't `open` them". `open` is only for a URL the user gave you, or a list
  page `back` could not return to (RV2-1 made all three statements of this rule match).
- TELLS.md B8 and `hdr.fetch_meta.*` are now TESTED, and the capture by hand is marked out of scope (#60 closed).
  DECISIONS.md records the result, the test-change rulings and the deferral to #153.

## Proof (key rows; full per-round tables below)
| check | result | evidence file |
|---|---|---|
| Final integration on the rebased code (3d1069d, which has the same code as HEAD): 101 PASS, 0 FAIL, nav-header checks pass | pass | [r4-verifier/loop3/integration-branch.txt](r4-verifier/loop3/integration-branch.txt) |
| Raw header log of that run (open = none/?1/no Referer, clicks = same-origin/?1/Referer) | pass | [r4-verifier/loop3/integration-branch/headers.jsonl](r4-verifier/loop3/integration-branch/headers.jsonl) |
| Main vs branch regression: no shared check is worse on the branch | pass | [r4-verifier/loop3/regression-compare.txt](r4-verifier/loop3/regression-compare.txt) |
| Mutation: `transitionType=link`/`address_bar` drops `Sec-Fetch-User`, so the gate discriminates | pass | [r1-verifier/mutation/results.json](r1-verifier/mutation/results.json) |
| Unit: `open` sends `transitionType=typed`, and a `link` mutant fails | pass | [r4-verifier/loop3/unit-test-mutation.txt](r4-verifier/loop3/unit-test-mutation.txt) |
| No code or test change since that integration run except DECISIONS.md and SKILL.md | pass | [review3/diff-checks.txt](review3/diff-checks.txt) |
| Tests since the tests commit: added lines only; earlier changed lines ruled in DECISIONS.md | pass | [review3/diff-checks.txt](review3/diff-checks.txt) |
| RV2-1 fixed: one consistent `open` rule in SKILL.md | pass | [rvf1-verifier/rv2-1-check.txt](rvf1-verifier/rv2-1-check.txt) |
| Branch based on current origin/main 9260b74; full unit suite 474 passed (macOS) | pass | [rebased-tests.txt](rebased-tests.txt) |
| Gates for every round | — | [gates.txt](gates.txt) |

Last verifier gate (rvf1-verifier): **pass**. Last reviewer gate (review3, which read the final diff): **pass**, with 4 nits.

## Unproven / not-exercised
- **Leg (c), the same URL typed by hand:** out of scope (#60, closed by triage).
- **Integration focus checks** (launch restore, no steal, new-tab restore): not exercised, because the screen was locked
  (`com.apple.loginwindow`, [r4-verifier/loop3/screen-state.txt](r4-verifier/loop3/screen-state.txt)). The diff does
  not touch `chrome.py` launch/focus code or the `restore_front` flow in `cli.py`.
- **The remaining signal is behavioural:** many `open`s look like many typed URLs with no `Referer`
  (`beh.nav.referer_broken`). The SKILL rule "Click links, don't `open` them" mitigates this, but nothing measures it.

## Deferred: follow-up #153
- RV2-2: the "Probe home" click result in `t_abx.py` section 9b is not checked.
- RV2-3: the typed-profile gate asserts only the launch `open`.
- RVF1-N1: two SKILL.md lines are over 120 columns.
- RV3-1 (stale wording of the `open` rule in REPORT, the PR body and DECISIONS.md) is fixed in this report and in DECISIONS.md.

## Decisions made without the user
- No change to how `open` navigates. The measurement shows it already matches the typed-URL profile.
- The reference for "typed URL" is the Fetch Metadata spec's profile. The capture by hand (leg c) is out of scope
  since the triage closed #60.
- Test-change rulings, in DECISIONS.md:
  - The c2 rebase renumbered the checks to `ALL_CHECKS[99..101]` and added one `abx back` (ruled by the r4 verifier).
  - The tests commit added a header-log argument to the probe server's `Popen` line (ruled by the gatekeeper).

  Neither removes or weakens an assertion.
- Merged with nits deferred to #153 rather than running another fix wave. Undo: revert the squash commit.

---

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-14-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration: 3 focus checks (launch restore, no steal, new-tab restore)", "(c) URL typed by hand in a throwaway Chrome, headers compared with abx open"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: nav-header checks fail before server logs headers (tests commit ac6d5e2) | pass | `r1-coder/red.txt` |
| integration: nav headers: open sends the typed-URL profile | pass | `r1-coder/integration.txt` |
| integration: nav headers: link click (same-tab + target=_blank) sends link profile with Referer | pass | `r1-coder/integration.txt` |
| integration: open and click header names/order identical apart from Referer | pass | `r1-coder/integration.txt` |
| side-by-side diff of 3 opens vs 2 clicks from the raw header log | pass | `r1-coder/nav-diff.txt` |
| integration: all other gating checks (44 non-focus) | pass | `r1-coder/integration.txt` |
| integration: 3 focus checks (launch restore, no steal, new-tab restore) | not-exercised | screen locked: frontmost=com.apple.loginwindow (integration.txt line 2; harness marks them FAIL 'NOT EXERCISED') |
| (c) URL typed by hand in a throwaway Chrome, headers compared with abx open | not-exercised | screen locked (frontmost=com.apple.loginwindow, integration.txt line 2) and it needs a person or OS keystrokes at the window; reference used instead: Fetch Metadata user-typed profile |
| unit suite | pass | `r1-coder/pytest.txt` |
| tests unchanged since tests commit | pass | `r1-coder/tests-diff.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-14-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["(c) URL typed by hand in a throwaway Chrome, compared with abx open", "focus checks in integration (launch restore, no steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run (160 passed) | pass | `r1-verifier/pytest.txt` |
| tests unchanged since tests commit ac6d5e2; no abx/ code or test change on the branch (no new CDP method) | pass | `r1-verifier/tests-diff.txt` |
| integration re-run: 3 nav-header gating checks PASS (open=typed profile; same-tab and target=_blank clicks = same-origin + Referer; identical header names/order apart from Referer); 44 other non-focus checks PASS | pass | `r1-verifier/integration.txt` |
| raw header log of the integration run (order as sent) | pass | `r1-verifier/integration/headers.jsonl` |
| abx open from a page and cross-origin (127.0.0.1 -> localhost) also send the typed profile (throwaway Chrome 9336, server 8781) | pass | `r1-verifier/mutation/results.json` |
| mutation: the gating profile check discriminates - Page.navigate transitionType=link or address_bar drops Sec-Fetch-User, a referrer param adds Referer; all three fail the typed profile, while typed/no-transitionType pass | pass | `r1-verifier/mutation/results.json` |
| (c) URL typed by hand in a throwaway Chrome, compared with abx open | not-exercised | screen locked: frontmost bundle com.apple.loginwindow (screen-locked.txt); needs a person or OS keystrokes at the window |
| focus checks in integration (launch restore, no steal, new-tab restore) | not-exercised | screen locked: integration.txt line 2 frontmost=com.apple.loginwindow; harness marks them NOT EXERCISED |

Findings:
- **V1** (should-fix) DECISIONS cites a SKILL rule "click links, `open` only URLs you were given or saw" as the remaining mitigation for beh.nav.referer_broken, but SKILL.md has no 'click links' rule: step 1 says open a URL 'the user gave you or one you saw on a page', which invites exactly the many-opens-no-Referer pattern and contradicts TELLS B8's mitigation ('open only for the entry URL'). The coder's conclusion (no code change, rely on the skill rule) rests on a rule that does not exist as written. — skill-vs-decisions.txt

### r2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-14-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration: 3 focus checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced: SKILL step 1 and the 'Don't guess URLs' rule invited open on URLs seen on a page; the DECISIONS quote did not exist in SKILL | pass | `r2-coder/../r1-verifier/skill-vs-decisions.txt` |
| V1 fixed: SKILL step 1 and rule now say click links, open only the URL the user gave; DECISIONS quotes it verbatim | pass | `r2-coder/skill-vs-decisions.txt` |
| V3: comment at the cmd_open Page.navigate call says transitionType=typed is load-bearing | pass | `r2-coder/skill-vs-decisions.txt` |
| unit suite | pass | `r2-coder/pytest.txt` |
| integration: all gating checks apart from focus (incl. 3 nav-header checks) | pass | `r2-coder/integration.txt` |
| integration: 3 focus checks | not-exercised | screen locked: frontmost=com.apple.loginwindow (integration.txt line 2); harness marks them FAIL 'NOT EXERCISED' |
| tests unchanged in r2 | pass | `r2-coder/tests-diff.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-14-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["(c) same URL typed by hand in a throwaway Chrome, compared with abx open", "integration focus checks (launch restore, no steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run: 160 passed | pass | `r2-verifier/pytest.txt` |
| tests untouched since tests commit ac6d5e2 (abx/tests, stealth-check/t_abx.py: empty diff) | pass | `r2-verifier/tests-diff.txt` |
| abx code change is a comment only (no new CDP method, allowlist unaffected) | pass | `r2-verifier/code-and-docs.txt` |
| integration re-run: 3 gating nav-header checks PASS, 47 PASS total; the only FAILs are the 3 focus checks marked NOT EXERCISED | pass | `r2-verifier/integration.txt` |
| every abx open in the integration run (launch, from loaded page tag=stale, slow, challenge) sends the typed profile; both link clicks send same-origin + Referer (raw header log) | pass | `r2-verifier/integration-opens.txt` |
| paths the gating checks miss (throwaway Chrome 9337, local server 8783): form GET submit via press Enter, 301-redirecting link click, 301-redirecting open, rel=noreferrer click, cross-site click all send human-plausible Fetch Metadata; open keeps Site=none/User=?1/no Referer across the redirect hop | pass | `r2-verifier/extra/run.txt` |
| header name order: identical for all opens, clicks and form submit; the redirect hop reorders client hints the same way for open and click (Chrome network stack, not CDP) | pass | `r2-verifier/extra/order-compare.txt` |
| V1 fix: SKILL rule 'Click links, don't open them' exists and DECISIONS quotes it verbatim; old 'open URLs seen on a page' wording gone | pass | `r2-verifier/code-and-docs.txt` |
| (c) same URL typed by hand in a throwaway Chrome, compared with abx open | not-exercised | screen locked: frontmost com.apple.loginwindow, CGSSessionScreenIsLocked=true (screen-state.txt); needs a person typing in the omnibox |
| integration focus checks (launch restore, no steal, new-tab restore) | not-exercised | screen locked (screen-state.txt; integration.txt marks them NOT EXERCISED) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration re-run by reviewer", "issue proof leg (c): URL typed by hand in the agent window"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 160 passed | pass | `r1-review/pytest.txt` |
| tests unchanged since tests commit ac6d5e2 (abx/tests, t_abx.py) | pass | `r1-review/tests-diff.txt` |
| no new CDP method: only abx change is a comment on the existing Page.navigate call | pass | `r1-review/pr-diff-code.txt` |
| cli.py comment 'link/address_bar drop Sec-Fetch-User' backed by raw data (v-link, v-addressbar: sec-fetch-user None) | pass | `r1-review/spot-checks.txt` |
| evidence matches claims: 3 nav-header gating checks PASS with raw headers in r2-verifier/integration.txt; focus checks honestly NOT EXERCISED | pass | `r1-review/spot-checks.txt` |
| docs updated: TELLS B8 + hdr.fetch_meta row, DECISIONS, SKILL.md open/click rule | pass | `r1-review/pr-diff-code.txt` |
| integration re-run by reviewer | not-exercised | only lane A runs integration; reviewer relied on r2-verifier/integration.txt (47 PASS, 3 focus NOT EXERCISED, screen locked) |
| issue proof leg (c): URL typed by hand in the agent window | not-exercised | needs a person at an unlocked screen; see followup-issue-search.txt (no follow-up issue exists) |

Findings:
- **R1** (should-fix) Issue #14's proof names three legs; leg (c), a URL typed by hand, was never captured (the reference is the Fetch Metadata spec profile). Merging with 'Closes #14' closes the only tracker for it: no open issue covers the hand-typed capture, yet TELLS/DECISIONS say 'hand-typed capture pending'. The pending item would then point at nothing. — followup-issue-search.txt (search returns only #14; PR body 'Closes #14')

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-14-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["R1 fix: follow-up issue filed and its number cited in PR, TELLS B8, DECISIONS", "integration"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 reproduced: no open or closed issue tracks the hand-typed capture; TELLS:31,84 and DECISIONS:83 leave it pending; PR body says 'A follow-up was proposed' with no number | pass | `rf1-coder/followup-state.txt` |
| R1 fix: follow-up issue filed and its number cited in PR, TELLS B8, DECISIONS | not-exercised | The orchestrator's hard rule says new issues go in new_issues and the coder does not file them, so the coder cannot file it here. The follow-up is drafted in this agent's new_issues output (labels needs-user, stealth, unproven). After the orchestrator files it, cite #N in TELLS.md:31 ('A hand-typed URL was not captured (screen locked)' -> add 'tracked in #N'), TELLS.md:84 ('hand-typed capture pending' -> 'hand-typed capture pending (#N)'), DECISIONS.md:83 ('Not yet compared with a URL typed by hand' -> add '(#N)') and the PR body line 26 ('A follow-up was proposed' -> 'Follow-up: #N'). |
| no code, test or doc change in rf1 | pass | `rf1-coder/no-change.txt` |
| unit suite | pass | `rf1-coder/pytest.txt` |
| integration | not-exercised | No code changed in rf1, and only lane A runs integration. The last run is r2-coder/integration.txt. |

### rf1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-14-review-fix-recheck", "round": 1, "role": "verifier", "failed_checks": ["R1: a follow-up issue tracks the hand-typed URL capture (leg c of #14) \u2014 gh issue list --state all for hand-typed / typed by hand / omnibox returns only #14; newest issue is #58, unrelated", "R1: PR #59 body cites the follow-up number \u2014 body line 26 still 'A follow-up was proposed.' with no number; line 1 still 'Closes #14'", "R1: TELLS.md B8 (lines 31, 84) and DECISIONS.md:83 cite the follow-up number \u2014 only #14 appears on the hand-typed lines; TELLS:84 still 'hand-typed capture pending'"], "not_exercised": ["regression: integration"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1: a follow-up issue tracks the hand-typed URL capture (leg c of #14) — gh issue list --state all for hand-typed / typed by hand / omnibox returns only #14; newest issue is #58, unrelated | fail | `rf1-verifier/r1-recheck.txt` |
| R1: PR #59 body cites the follow-up number — body line 26 still 'A follow-up was proposed.' with no number; line 1 still 'Closes #14' | fail | `rf1-verifier/r1-recheck.txt` |
| R1: TELLS.md B8 (lines 31, 84) and DECISIONS.md:83 cite the follow-up number — only #14 appears on the hand-typed lines; TELLS:84 still 'hand-typed capture pending' | fail | `rf1-verifier/r1-recheck.txt` |
| no code changed since r2-verifier (only review/coder evidence added) | pass | `rf1-verifier/diff-since-r2-verifier.txt` |
| regression: unit suite — 160 passed | pass | `rf1-verifier/pytest.txt` |
| regression: integration | not-exercised | No code or browser behaviour changed since r2 (diff-since-r2-verifier.txt shows evidence files only), and only lane A runs integration. Last run: r2-coder/integration.txt, re-checked in r2-verifier. |

Findings:
- **R1** (should-fix) Still open after fix wave 1. The coder could not file issues under the hard rule, so it drafted the follow-up in new_issues (rf1-coder/verdict.json). Nobody filed it. Merging PR #59 with 'Closes #14' would close the only issue that tracks leg (c), the hand-typed URL capture, and leave 'hand-typed capture pending' in TELLS/DECISIONS with no tracker. — r1-recheck.txt

### r2-review — code-reviewer round 2

gate: `{"gate": "fail", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": ["R1 (round 1 should-fix) fixed: follow-up issue for hand-typed leg (c) exists and is cited in PR/TELLS/DECISIONS"], "not_exercised": ["integration re-run by reviewer", "issue proof leg (c): same URL typed by hand in the agent window"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 160 passed | pass | `r2-review/pytest.txt` |
| tests unchanged since tests commit ac6d5e2 (abx/tests, stealth-check/t_abx.py): empty diff | pass | `r2-review/tests-diff.txt` |
| no CDP call added or removed in abx/abx (only a comment on the existing Page.navigate call); allowlist unaffected | pass | `r2-review/cdp-calls.txt` |
| evidence proves the change: r2-verifier integration has the 3 gating nav-header checks PASS with raw headers; its header log shows every open (it, stale, slow, chal) Site=none/User=?1/no Referer and both clicks same-origin + Referer | pass | `r2-review/spot-checks.txt` |
| docs updated with behaviour: TELLS B8 + hdr.fetch_meta row, DECISIONS, SKILL open/click rule; site notes and README do not contradict the narrowed open rule | pass | `r2-review/pr-diff-code.txt` |
| R1 (round 1 should-fix) fixed: follow-up issue for hand-typed leg (c) exists and is cited in PR/TELLS/DECISIONS | fail | `r2-review/r1-recheck.txt` |
| integration re-run by reviewer | not-exercised | only lane A runs integration; no browser-facing code changed since r2-verifier's run (rf1-verifier/diff-since-r2-verifier.txt) |
| issue proof leg (c): same URL typed by hand in the agent window | not-exercised | needs a person at an unlocked screen (r2-verifier/screen-state.txt); not possible in this loop |

Findings:
- **R1** (should-fix) Carried from round 1, still unfixed. Issue #14's proof leg (c), a URL typed by hand, was never captured. No issue tracks it (search returns only #14; newest issue is #58). PR body line 26 says only 'A follow-up was proposed.' Merging with 'Closes #14' closes the only tracker. TELLS.md:84 would then say 'hand-typed capture pending' with nothing behind it. The coder cannot file issues under the loop's rules, so the orchestrator must file it. — r1-recheck.txt

### rf2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-14-review-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["R1 fix: follow-up issue filed and #N cited in TELLS.md:31, TELLS.md:84, DECISIONS.md:83 and PR body line 26", "integration"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 reproduced again: no issue tracks the hand-typed capture (newest issue is #58; the search finds only #14) | pass | `rf2-coder/followup-state.txt` |
| R1 fix: follow-up issue filed and #N cited in TELLS.md:31, TELLS.md:84, DECISIONS.md:83 and PR body line 26 | not-exercised | Blocked on the orchestrator. Under the hard rule the coder may not file issues, and citing a number that does not exist would be a fabrication. The follow-up is drafted again in this agent's new_issues output, the same as in rf1. This round repeats rf1, so the loop does not converge until the orchestrator files the issue. After that, the four one-line citations are mechanical: TELLS.md:31 add 'tracked in #N'; TELLS.md:84 'hand-typed capture pending (#N)'; DECISIONS.md:83 add '(#N)'; PR body 'A follow-up was proposed' -> 'Follow-up: #N'. |
| no code, test or doc change in rf2 | pass | `rf2-coder/followup-state.txt` |
| unit suite | pass | `rf2-coder/pytest.txt` |
| integration | not-exercised | No code changed, and only lane A runs integration. The last run is r2-coder/integration.txt. |

### rf2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-14-review-fix-recheck", "round": 2, "role": "verifier", "failed_checks": ["R1: a follow-up issue tracks the hand-typed URL capture (leg c of #14). gh issue searches for hand-typed / typed by hand / hand typed / omnibox return only #14; newest issue is still #58", "R1: PR #59 body cites the follow-up number. Line 26 still reads 'A follow-up was proposed.' and line 1 still 'Closes #14'", "R1: TELLS.md:31, TELLS.md:84 and DECISIONS.md:83 cite the follow-up number. No #N on those lines; TELLS:84 still 'hand-typed capture pending'"], "not_exercised": ["regression: integration"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1: a follow-up issue tracks the hand-typed URL capture (leg c of #14). gh issue searches for hand-typed / typed by hand / hand typed / omnibox return only #14; newest issue is still #58 | fail | `rf2-verifier/r1-recheck.txt` |
| R1: PR #59 body cites the follow-up number. Line 26 still reads 'A follow-up was proposed.' and line 1 still 'Closes #14' | fail | `rf2-verifier/r1-recheck.txt` |
| R1: TELLS.md:31, TELLS.md:84 and DECISIONS.md:83 cite the follow-up number. No #N on those lines; TELLS:84 still 'hand-typed capture pending' | fail | `rf2-verifier/r1-recheck.txt` |
| no non-evidence change since r2-verifier (git diff --stat dcddab5 HEAD excluding evidence/ is empty) | pass | `rf2-verifier/r1-recheck.txt` |
| regression: unit suite, 160 passed | pass | `rf2-verifier/pytest.txt` |
| regression: integration | not-exercised | No code or browser behaviour changed since r2-verifier (r1-recheck.txt: empty non-evidence diff), and only lane A runs integration. The last run is r2-coder/integration.txt. |

Findings:
- **R1** (should-fix) Still open after fix wave 2. This is the third round with the same state. The coder may not file issues, and nobody else has filed the drafted follow-up. Merging PR #59 with 'Closes #14' would close the only issue that tracks leg (c), the hand-typed URL capture, and leave 'hand-typed capture pending' in TELLS and DECISIONS with no tracker. The loop will not converge until the orchestrator files the issue. — r1-recheck.txt

### r3-review — code-reviewer round 3

gate: `{"gate": "fail", "stage": "07-review", "round": 3, "role": "code-reviewer", "failed_checks": ["R1 (carried should-fix): follow-up issue for hand-typed leg (c) exists and is cited in PR body/TELLS/DECISIONS"], "not_exercised": ["integration re-run by reviewer", "issue proof leg (c): same URL typed by hand in the agent window"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 160 passed | pass | `r3-review/pytest.txt` |
| tests unchanged since tests commit ac6d5e2 (abx/tests, stealth-check/t_abx.py): empty diff | pass | `r3-review/diff-checks.txt` |
| no CDP call added or removed in abx/abx (only a comment on the existing Page.navigate call); allowlist unaffected | pass | `r3-review/diff-checks.txt` |
| no non-evidence change since r2-verifier's run (dcddab5..HEAD) | pass | `r3-review/diff-checks.txt` |
| evidence proves the change: r2-verifier integration has the 3 gating nav-header checks PASS with raw headers; the only 3 FAILs are focus checks marked NOT EXERCISED (screen locked) | pass | `r3-review/spot-checks.txt` |
| cli.py comment 'link/address_bar drop Sec-Fetch-User' is backed by raw headers: v-link and v-addressbar document GETs carry no Sec-Fetch-User, typed/none carry ?1 | pass | `r3-review/spot-checks.txt` |
| R1 (carried should-fix): follow-up issue for hand-typed leg (c) exists and is cited in PR body/TELLS/DECISIONS | fail | `r3-review/r1-recheck.txt` |
| integration re-run by reviewer | not-exercised | only lane A runs integration; no non-evidence change since r2-verifier's run (diff-checks.txt) |
| issue proof leg (c): same URL typed by hand in the agent window | not-exercised | needs a person at an unlocked screen (r2-verifier/screen-state.txt); not possible in this loop |

Findings:
- **R1** (should-fix) Carried from rounds 1-2, unchanged. Leg (c) of #14 (a URL typed by hand) was never captured, and no issue tracks it: searches return only #14, newest issue is #58. Merging with 'Closes #14' closes the only tracker and leaves 'hand-typed capture pending' in TELLS.md:84 pointing at nothing. This is NOT a coder fix: the coder may not file issues, so another coder/verifier wave cannot converge (rf1, rf2 repeated the same state). Owner: orchestrator. — r1-recheck.txt

### rf4-coder — coder round 4

gate: `{"gate": "pass", "stage": "issue-14-review-fix", "round": 4, "role": "coder", "failed_checks": [], "not_exercised": ["integration"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fix: #60 cited at TELLS.md:31, TELLS.md:84, DECISIONS.md:83 (grep before = no hits, after = 3 hits) | pass | `rf4-coder/r1-repro.txt` |
| unit suite | pass | `rf4-coder/pytest.txt` |
| tests untouched | pass | `rf4-coder/tests-untouched.txt` |
| integration | not-exercised | Docs-only diff (diff.txt: TELLS.md, DECISIONS.md), no code path changed; screen locked (screen-state.txt). Last integration run is r2-coder/integration.txt; r4-verifier ran the main-vs-branch regression. |

### c2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-14-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no steal, new-tab restore)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch rebased onto origin/main 9260b74 (macOS): 474 passed | pass | `c2-coder/rebased-tests.txt` |
| integration on the rebased branch: 101 PASS, 0 FAIL, exit 0; the 3 nav-header checks pass (open = typed profile, both link clicks = same-origin + Referer, same header order apart from Referer); main's #106 back checks still pass after the 9b placement | pass | `c2-coder/integration.txt` |
| issue proof legs (a) open and (b) link click: raw request headers logged by the local server | pass | `c2-coder/integration/headers.jsonl` |
| new unit test: open navigates with transitionType=typed; fails on a typed->link mutant (mutation reverted) | pass | `c2-coder/unit-test-nav.txt` |
| tests untouched since the rebased tests commit 4d36987 (only an added unit test file this round) | pass | `c2-coder/tests-diff.txt` |
| R1 re-scoped: TELLS.md:31, :89 and DECISIONS.md:83-84 state leg (c) is out of scope (#60 closed by triage); no 'pending' wording left | pass | `c2-coder/rebase-and-r1.txt` |
| integration focus checks (launch restore, no steal, new-tab restore) | not-exercised | screen locked: frontmost com.apple.loginwindow (screen-state.txt); t_abx reports them as not exercised |
| main-vs-branch regression run | not-exercised | verifier's job this round; r4-verifier/regression-compare.txt is the last one (pre-rebase) |

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-14-verify-c2", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 3d1069d (rebased on origin/main 9260b74, macOS): 474 passed | pass | `r4-verifier/loop3/pytest.txt` |
| integration on branch: 101 PASS, 0 FAIL, exit 0; 3 focus checks NOT-EXERCISED (screen locked) | pass | `r4-verifier/loop3/integration-branch.txt` |
| issue proof legs (a) open and (b) link click: open = typed-URL profile (Sec-Fetch-Site none, User ?1, no Referer); same-tab and target=_blank clicks = same-origin + Referer of the page clicked on; same header names/order apart from Referer; raw headers logged by the local server | pass | `r4-verifier/loop3/integration-branch/headers.jsonl` |
| issue proof leg (c) typed by hand: re-scoped out by triage (#60 closed not-planned, owner comment records the reason); TELLS.md:31, :89 and DECISIONS.md:83-84 say so, no 'pending' wording left | pass | `r4-verifier/loop3/r1-recheck.txt` |
| regression main vs branch: same reproduction (branch stealth-check/) on origin/main's abx gives 101 PASS 0 FAIL, identical to the branch; origin/main's own t_abx shares 101 checks with the branch, the only difference is #34 wait-popup FAIL on main / PASS on branch (known flake #149, wait code untouched by the branch) — main never does better | pass | `r4-verifier/loop3/regression-compare.txt` |
| tests untouched since rebased tests commit 4d36987 except the added abx/tests/test_nav_headers.py (additions only); changed lines vs original ac6d5e2 (ALL_CHECKS 46-48 -> 99-101, one added abx('back')) ruled accepted in DECISIONS.md | pass | `r4-verifier/loop3/tests-diff.txt` |
| fix-wave unit test discriminates: test_nav_headers passes as committed, fails on a transitionType=link mutant (reverted) | pass | `r4-verifier/loop3/unit-test-mutation.txt` |
| integration focus checks (launch restore, no steal, new-tab restore) | not-exercised | screen locked: frontmost com.apple.loginwindow (loop3/screen-state.txt); t_abx reports them NOT-EXERCISED. Diff touches no launch/focus code (cli.py change is a comment). |

### review2 — code-reviewer (burn-down loop 3, round 1; folder review2 because r1-review exists from loop 1) round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer (burn-down loop 3, round 1; folder review2 because r1-review exists from loop 1)", "failed_checks": [], "not_exercised": ["issue proof leg (c) URL typed by hand", "integration focus checks"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 7802156 (macOS): 474 passed | pass | `review2/pytest.txt` |
| tests untouched since tests commit 4d36987 except added test_nav_headers.py (no removed lines); earlier rebase changes ruled in DECISIONS.md '#14 test-change ruling on the c2 rebase' | pass | `review2/diff-checks.txt` |
| no CDP method added or removed; test_allowlist.py unchanged | pass | `review2/diff-checks.txt` |
| issue proof legs (a) open and (b) link click: headers logged, diffed, typed/link profiles and same order (branch integration 101 PASS 0 FAIL) | pass | `review2/../r4-verifier/loop3/integration-branch.txt` |
| issue proof leg (c) URL typed by hand | not-exercised | Out of scope by triage: #60 closed NOT_PLANNED (../r4-verifier/loop3/issue-60.json); needs a person at an unlocked screen; screen locked (../r4-verifier/loop3/screen-state.txt) |
| main-vs-branch regression run: no shared check worse on branch | pass | `review2/../r4-verifier/loop3/regression-compare.txt` |
| integration focus checks | not-exercised | screen locked (com.apple.loginwindow) during the loop-3 integration run: ../r4-verifier/loop3/screen-state.txt |

Findings:
- **RV2-1** (should-fix) The PR narrows `open` to 'only for the start URL the user gave you' (line 33) and 'open only a URL the user gave you' (line 215), but line 190 (from main's #106, now on this rebased branch) still tells the agent to '`open` the list URL again only if that fails' after `back` - a URL the agent got from the page, not from the user. The shipped skill now contradicts itself; an agent following line 190 does exactly what line 215 forbids. — spot-checks.txt (grep of lines 33/190/215; git blame shows 190 from main 1e7ef285)

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-14-review-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV2-1 fix: SKILL.md lines 33, 190-192, 215-216 now state one consistent rule (open only a user-given URL, or a list page back could not return to); before/after grep of every `open` mention | pass | `rvf1-coder/after-grep.txt` |
| unit suite (474 passed) | pass | `rvf1-coder/pytest.txt` |
| tests untouched in this wave (empty diff for abx/tests and stealth-check/t_abx.py) | pass | `rvf1-coder/tests-untouched.txt` |
| integration | not-exercised | Docs-only diff (diff.txt: skills/browser/SKILL.md only), no code path changed; screen locked (screen-state.txt: com.apple.loginwindow). Last integration/regression runs: r4-verifier. |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-14-review-fix-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV2-1 fixed: SKILL.md :33, :191-192 and :216-217 now state one rule (open only a user-given URL, or the list page back could not return to); no other open-rule statement contradicts it | pass | `rvf1-verifier/rv2-1-check.txt` |
| unit suite on HEAD c81e091 (contains origin/main 9260b74): 474 passed | pass | `rvf1-verifier/pytest.txt` |
| tests and code untouched by fix wave (empty diff b805915..c81e091 for abx/tests, stealth-check/t_abx.py, abx/abx) | pass | `rvf1-verifier/tests-untouched.txt` |
| integration run | not-exercised | Fix wave is docs-only (fix-wave-diff-stat.txt: skills/browser/SKILL.md plus evidence), no browser behaviour changed, so no integration run was required; screen also locked (screen-state.txt: com.apple.loginwindow). Last integration/regression runs: r4-verifier. |

### review3 — code-reviewer (burn-down loop 3, round 2; folder review3 because r2-review (loop 1) and review2 (loop 3 round 1) exist) round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer (burn-down loop 3, round 2; folder review3 because r2-review (loop 1) and review2 (loop 3 round 1) exist)", "failed_checks": [], "not_exercised": ["issue proof leg (c) URL typed by hand", "integration focus checks"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD 8c8a128 (merge-base = origin/main 9260b74), macOS: 474 passed | pass | `review3/pytest.txt` |
| tests untouched since tests commit 4d36987: only added abx/tests/test_nav_headers.py, 0 removed/changed lines (earlier rebase changes ruled in DECISIONS.md) | pass | `review3/diff-checks.txt` |
| no CDP method added or removed; test_allowlist.py unchanged | pass | `review3/diff-checks.txt` |
| issue proof legs (a) open and (b) link click: branch integration 101 PASS 0 FAIL on 3d1069d; code unchanged since (only DECISIONS.md + SKILL.md); raw headers.jsonl shows open=none/?1/no Referer, clicks=same-origin/?1/Referer of the page clicked on | pass | `review3/../r4-verifier/loop3/integration-branch.txt` |
| issue proof leg (c) URL typed by hand | not-exercised | Out of scope by triage: #60 closed (../r4-verifier/loop3/issue-60.json); needs a person at an unlocked screen |
| main-vs-branch regression run: no shared check worse on branch (only diff: #34 wait check main=FAIL branch=PASS) | pass | `review3/../r4-verifier/loop3/regression-compare.txt` |
| integration focus checks | not-exercised | screen locked (com.apple.loginwindow) during the loop-3 integration run: ../r4-verifier/loop3/screen-state.txt |
