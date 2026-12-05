# REPORT — #12 Pacing: per-window caps per site (PR #57)

**Goal.** Besides the log-normal gap, abx enforces per-site budgets over 10 s / 1 min / 10 min / 1 h / 24 h windows (TELLS D1), so a long `/loop` or a big task cannot exceed human-plausible act counts on one site. A cap hit **waits and says so** on stderr; it never fails. Tier: small (pace.py + one log field; no new CDP method). Intent: `evidence/issues/12-pacing-window-caps/INTENT.md`.

## What changed
- `abx/abx/pace.py`: `DEFAULT_CAPS = {"10s": 5, "1m": 20, "10m": 120, "1h": 400, "24h": 2000}`; `window_s()`; `Pacer.caps(domain)` merges defaults <- `pacing.json` `caps["*"]` <- `caps[domain]` (`null` turns a window off; a bad window key or value -> `ValueError` mentioning `pacing.json caps`). `before()` records each reserved slot per domain (`hist`, pruned to the longest window) and moves the slot until every window has room, printing `paced: waiting 16.4s (cap 2 per 30s on ::1)` before it sleeps. `after()` also records a landed (cross-site) domain. A non-empty `pacing.json` that is not valid JSON now raises and is left untouched (before: silently reset to `{}`, dropping the user's caps and any 429 hold; review R2-1). An empty file is still fresh state.
- `abx/abx/cli.py`: action-log rows carry `cap` (`"N/W"` or null) next to `waited_s`.
- `stealth-check/t_abx.py`: two additive `caps:` checks (200-answering server on `[::1]`, pacing on, caps `2/30s`).
- Docs: `skills/browser/SKILL.md` (caps, plus long-wait timeout advice that covers cap and backoff waits, review R1), `README.md`, `DESIGN-abx.md`, `TELLS.md` D1, `DECISIONS.md` (#12 section), `abx/tests/CONTRACT.md`.

## Proof
Paths are relative to `evidence/issues/12-pacing-window-caps/`.

| check | result | evidence file |
|---|---|---|
| red run before implementation (new cap tests fail) | pass | `r1-coder/red.txt` |
| unit suite after the last code change (79034d2): 189 passed | pass | `rf2-verifier/unit_pytest.txt` |
| unit suite on the branch rebased onto main 9f1bb39: 220 passed (macOS, local) | pass | `rebased-tests.txt` |
| tests diff vs main after the rebase: only the already-ruled CONTRACT.md spec rows changed; t_abx.py and unit tests additive | pass | `rebase-tests-diff-vs-main.txt` |
| integration: third `abx open` under a 2/30s cap waits, stderr `paced: waiting 24.2s (cap 2 per 30s on ::1)`, log row `('cap3', 24.21, '2/30s')` | pass | `r1-verifier/integration.txt` (line 37) |
| integration: the server sees `/cap3` 30.02 s after `/cap1` | pass | `r1-verifier/integration.txt` (line 38) |
| e2e: two agents in parallel on one domain under caps 2/20s + 3/1m, no window exceeded | pass | `r1-verifier/e2e-summary.json`, `r1-verifier/e2e-transcript.txt` |
| property: 2500 acts with default caps never exceed any window | pass | `r1-verifier/probe_caps.txt` |
| malformed caps value fails loud, no request sent, `pacing.json` kept | pass | `r1-verifier/e2e-summary.json` |
| invalid-JSON `pacing.json`: every Pacer entry point raises, file byte-identical, 429 hold honoured after the typo is fixed (waited 136.7 s) | pass | `rf2-verifier/probe_rf2v.txt` |
| empty `pacing.json` is fresh state | pass | `rf2-verifier/probe_rf2v.txt` (section 4) |
| no new CDP method; allowlist test passes | pass | `r1-verifier/no-new-cdp.txt`, `r3-review/no-new-cdp.txt` |
| test changes after the tests commit (31cc9f5) are additive or stricter, ruled in `DECISIONS.md` | pass | `r1-verifier/baseline-tests-vs-head.txt`, `r1-verifier/tests-untouched-diff.txt` |
| gate for every verdict (last verifier rf2: pass; last reviewer r3: pass-with-fixes) | pass | `gates.txt` |

## Unproven / not exercised
- **Integration focus checks (3)** in `r1-verifier/integration.txt` (launch restore, no focus steal, restore after new-tab click) print `FAIL ... NOT EXERCISED: screen locked (frontmost=loginwindow)`. They are unrelated to pacing and count as not exercised, not passed.
- **Integration was not re-run after the fix waves** (rf1: SKILL.md text; rf2: the invalid-JSON branch of `Pacer._state` plus unit tests). Neither changes browser behaviour; the r1-verifier run stands.
- The default cap values are reasoned guesses at human-plausible rates, not measured (`DECISIONS.md`).
- No real-site acceptance run (not in this loop's budget).
- **Integration on the rebased tree** (caps checks renumbered to 51/52 next to main's #16 probe checks): not run; see Decisions.

## Deferred should-fix and nits
Follow-up issue: **#112** (R3-1, R3-2/R2-2/RF2V-1, RF2V-2, V3, C2); V1/V2/V4 are in **#58**.

- **R3-1 (should-fix, deferred to #112):** an invalid `pacing.json` makes every paced act fail with `... is not valid JSON (...); fix or delete it`. SKILL.md says nothing about this error, and following "delete it" drops the user's caps and any 429 hold (`r3-review/probe_r3.txt` section 3: the next act waited 0 s). Suggested text-only fix: change the message to "ask the user to fix it (deleting it drops 429 holds and caps)"; add one SKILL.md sentence ("stop and tell the user; do not edit or delete it"); add one CONTRACT.md clause.
- **R3-2 / R2-2 / RF2V-1 (nits):** `after()` runs in `act()`'s `finally` and can raise on bad config after the act already ran (pace-skipped domains, a bad landed-domain cap), so the act can look failed or its real error can be hidden. This needs a broken config, and it errs toward waiting.
- **RF2V-2 (nit):** valid JSON that is not an object (`[]`) gives `AttributeError` instead of the clear message; the file is kept.
- **V1 / V2 / V4 (nits, filed as #58):** loads that land on another domain are recorded but not capped; wrong-shaped `caps` (`{"*": 300}`) give `TypeError`; `hist` for a domain that is not visited again is never pruned (`r1-verifier/probe_caps.txt`).
- **V3 (nit):** windows are enforced on reserved slot times, not on when the request reaches the server, so navigation latency jitter can let the server see a window boundary slightly early.
- **C2 (nit):** the caps integration check is timing-based (it passes only if two gaps plus overhead stay under 30 s).

## Decisions made without you
- Default caps 5/10s, 20/1m, 120/10m, 400/1h, 2000/24h, kept in code (not written into `pacing.json`) so changing them reaches existing installs (`DECISIONS.md`).
- A cap hit waits, never fails, because failing pushes the agent toward retrying (the early retry D1/D12 warn about).
- Per-IP and per-query caps from TELLS D1 are not modelled.
- A non-empty invalid `pacing.json` now stops every paced act until it is fixed (review R2-1), instead of being reset.
- Test ruling (review R1-R3; gatekeeper acting for the orchestrator): the post-baseline edit to `test_caps_override_order_and_null_disables` is accepted. The original arithmetic was wrong (b.com's 2.5 s gap had already advanced the fake clock) and the new assertion is stricter (it lands exactly 60 s after the first a.com slot). The other test changes are additions. Recorded in `DECISIONS.md`.
- Merged with R3-1 (should-fix) deferred, which the burn-down gate allows for a reviewer gate of pass-with-fixes.
- Rebase onto main (loop 3): `stealth-check/t_abx.py` conflicted with main's A4/A11/B3 probe checks (#16), which took `ALL_CHECKS[46..50]`. Both kept; the two `caps:` checks moved to `ALL_CHECKS[51]`/`[52]` and run as step 10c after main's 10b probe controls (still before the challenge check). No check text or condition changed. Integration was not re-run after the rebase (single integration lane; not this gatekeeper's lane), so the renumbered caps checks are not-exercised on the rebased tree; the r1-verifier run on the pre-rebase tree stands. Recorded in `DECISIONS.md`.
- DECISIONS.md, README.md and SKILL.md conflicts with #19 (named profiles) resolved by keeping both texts.

## Per-verdict tables (generated by report.py)

### r1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-12-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: 19 new cap tests fail on the tests commit 31cc9f5 (no DEFAULT_CAPS/window_s/caps, no cap wait) | pass | `r1-coder/red.txt` |
| unit suite green (187 passed), incl. CDP allowlist (no new CDP method) | pass | `r1-coder/unit.txt` |
| integration caps: third open under a 2/30s cap on [::1] waits, stderr 'paced: waiting 16.4s (cap 2 per 30s on ::1)', actions.jsonl row waited_s 16.364 cap '2/30s' | pass | `r1-coder/integration.txt` |
| integration caps: server hit times /cap1 0.0 s, /cap2 12.19 s, /cap3 30.01 s | pass | `r1-coder/integration.txt` |
| raw actions.jsonl rows for ::1 (cap null on cap1/cap2, '2/30s' on cap3) and pacing.json hist | pass | `r1-coder/integration-actions-caps.jsonl.txt` |
| integration: all other non-focus checks still pass incl. 429 backoff after the caps check (46 PASS) | pass | `r1-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: frontmost=com.apple.loginwindow during the run (integration.txt FAIL lines say NOT EXERCISED); unrelated to this change |
| test files changed after the tests commit: listed and justified in DECISIONS.md (#12 section) | pass | `r1-coder/test-diff.txt` |

Findings:
- **C1** (should-fix) Test files changed after the tests commit: one new unit test's fake-clock arithmetic was wrong (expected >= 60 s but b.com's 2.5 s gap wait had already advanced the clock; now asserts the exact landing time, stricter); test_bad_cap_value_raises added after implementation (a 0 cap crashed with IndexError on empty history); CONTRACT.md documents the new interface; t_abx.py gained the two additive caps checks. No existing test weakened. Recorded in DECISIONS.md for the orchestrator to rule on. — test-diff.txt

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-12-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (3)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 303949d: 187 passed | pass | `r1-verifier/unit.txt` |
| tests-untouched: test_pace.py, CONTRACT.md, t_abx.py changed after tests commit 31cc9f5; the one modified assertion (a.com wait >= 60 s) was wrong at baseline - the baseline file run against HEAD waits 57.47 s after a 2.53 s b.com sleep, i.e. lands exactly t0+60; replacement asserts landing time exactly (stricter); other changes additive; recorded in DECISIONS.md | pass | `r1-verifier/baseline-tests-vs-head.txt` |
| tests-untouched raw diff | pass | `r1-verifier/tests-untouched-diff.txt` |
| integration (throwaway Chrome 9335): 46 PASS incl. 'caps: third open ... waits (announced), logged' (stderr 'paced: waiting 24.2s (cap 2 per 30s on ::1)', log cap '2/30s') and server sees /cap3 30.02 s after /cap1; 429 checks still pass | pass | `r1-verifier/integration.txt` |
| integration focus checks (3) | not-exercised | screen locked: frontmost=com.apple.loginwindow (frontmost-before-integration.txt; integration.txt FAIL lines say NOT EXERCISED); unrelated to this change |
| e2e real CLI, two agents in parallel on one domain ([::1], throwaway Chrome 9336) under caps 2/20s + 3/1m: all 6 opens exit 0, every cap wait announced on stderr with the cap and logged in actions.jsonl (cap '2/20s'/'3/1m', waited_s up to 54.9 s); server hits at 0.16, 3.77, 20.14, 60.14, 63.77, 80.13 s | pass | `r1-verifier/e2e-summary.json` |
| e2e raw transcript and actions.jsonl | pass | `r1-verifier/e2e-transcript.txt` |
| property: 2500 acts on one domain with default caps never exceed any window (max 5/20/120/400/2000), all five caps trigger; 200 random-cap trials with two Pacers on one file: 0 window violations; before() 1.2 ms with full 24 h history | pass | `r1-verifier/probe_caps.txt` |
| malformed caps config fails loud (exit 1, error line), no request reaches the server, pacing.json left intact | pass | `r1-verifier/e2e-summary.json` |
| no new CDP method in abx/abx diff; allowlist test passes | pass | `r1-verifier/no-new-cdp.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-12-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration re-run by reviewer"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 19c2455: 187 passed | pass | `r1-review/unit.txt` |
| evidence proves the change: coder actions.jsonl rows show cap3 waited_s 16.364 cap '2/30s' (cap1/cap2 cap null); verifier integration line 37-38 PASS, server sees /cap3 30.02 s after /cap1 | pass | `r1-review/../r1-coder/integration-actions-caps.jsonl.txt` |
| post-baseline test change justified: baseline assertion (wait >= 60) fails against HEAD with 57.47 s because the clock already advanced 2.5 s; replacement asserts exact landing t0+60 (stricter); other test edits additive | pass | `r1-review/../r1-verifier/baseline-tests-vs-head.txt` |
| no new CDP method in abx/abx diff | pass | `r1-review/../r1-verifier/no-new-cdp.txt` |
| probe: a cap wait killed mid-sleep keeps its reserved slot (errs toward waiting, +6 s on retry); longest single wait under default caps is 70048 s (19.5 h, cap 2000/24h) | pass | `r1-review/probe_review.txt` |
| integration re-run by reviewer | not-exercised | only lane A runs integration; coder and verifier runs (r1-verifier/integration.txt) already cover the caps checks |

Findings:
- **R1** (should-fix) Cap waits can be very long (up to ~19.5 h for the 24h cap, up to ~1 h for the 1h cap, minutes for 10m), all inside one abx command. The guidance 'Give that command a long enough timeout, or work on another site meanwhile' sits in the 429 sentence only, so a naive agent reading the cap paragraph has no instruction for a wait longer than its tool timeout; when its harness kills abx mid-wait the reserved slot stays recorded and the retry waits again (probe_review.txt section 1). — probe_review.txt: '2. 2001 back-to-back acts, default caps: longest single wait 70048s (19.46 h), cap=2000/24h'; section 1 shows hist [0.0, 3.0, 60.0] after a killed wait

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-12-coder-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration not re-run: doc-only change, no code touched"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1: SKILL.md timeout advice now covers any long 'paced: waiting' (cap or backoff), says waits can last hours for the daily cap, and that a killed wait still counts (doc-only diff) | pass | `rf1-coder/diff.txt` |
| unit suite green after the edit (187 passed) | pass | `rf1-coder/unit.txt` |
| integration not re-run: doc-only change, no code touched | not-exercised | diff.txt touches only skills/browser/SKILL.md |

### rf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify-fix-wave-1", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: SKILL.md long-wait advice now covers any `paced: waiting` (cap or backoff), says up to hours for the daily cap, and that a killed wait still counts; matches review probe (19.46 h max wait, killed slot kept in hist) | pass | `rf1-verifier/fix_diff.txt` |
| fix wave is docs-only (only skills/browser/SKILL.md outside evidence changed in cd3b36f) | pass | `rf1-verifier/fix_diff.txt` |
| unit regression: cd abx && uv run pytest -q (187 passed) | pass | `rf1-verifier/unit_pytest.txt` |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-12-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration re-run by reviewer"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 7574995: 187 passed | pass | `r2-review/unit.txt` |
| no new CDP method in the abx/abx diff | pass | `r2-review/no-new-cdp.txt` |
| evidence proves the change: r1-verifier integration lines 37-38 PASS; cap3 waited 24.21 s with cap '2/30s', server sees /cap3 30.02 s after /cap1; ALL_CHECKS[46]/[47] are the two caps checks (len 48) | pass | `r2-review/../r1-verifier/integration.txt` |
| property test test_default_caps_never_exceeded asserts the pacer's real reserved slots (ft.t += before() is a single advance; slots == hist, worst 5/20/120/400) | pass | `r2-review/probe_r2.txt` |
| R1 (round 1 should-fix) closed: SKILL.md long-wait advice covers cap waits | pass | `r2-review/../rf1-verifier/fix_diff.txt` |
| integration re-run by reviewer | not-exercised | only lane A runs integration; no browser-behaviour change since the r1-verifier run (fix wave was SKILL.md only) |

Findings:
- **R2-1** (should-fix) This PR makes pacing.json a hand-edited config file (README/SKILL.md tell the user to put "caps" there), but _state still treats any unparsable file as {} and rewrites it. One typo in the user's edit silently erases the caps they wrote, the 429/503 backoff holds and the cap history: the next act on a held domain goes immediately (waited 0.0 s instead of ~120 s). The issue says a cap 'never fails silently'; this fails silently and in the unsafe direction (an early retry, D12). — probe_r2.txt section 3: 'next before(\'example.com\') waited 0.0s (the 429 hold was ~120-144 s)'; 'file after that act: {"next": {...}, "hist": {...}}' (caps and backoff gone)

### rf2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-12-coder-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration (stealth-check/t_abx.py) not run by coder: lane A only; change is a pure file-parse path covered by unit tests, CLI surfaces any ValueError as 'error: ValueError: ...' exit 1 via Run.main's generic handler"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R2-1: reviewer's section-3 scenario (429 hold + caps, then a trailing-comma hand-edit): before() now raises ValueError '<path> is not valid JSON (...); fix or delete it', the file is left byte-identical and nothing sleeps/acts | pass | `rf2-coder/probe_rf2.txt` |
| new unit tests: empty pacing.json is still fresh state; invalid pacing.json raises and is kept unchanged (test_pace.py) | pass | `rf2-coder/unit.txt` |
| unit suite green (189 passed, was 187) | pass | `rf2-coder/unit.txt` |
| no CDP method added (diff touches only pace.py JSON parse and test_pace.py) | pass | `rf2-coder/diff.txt` |
| integration (stealth-check/t_abx.py) not run by coder: lane A only; change is a pure file-parse path covered by unit tests, CLI surfaces any ValueError as 'error: ValueError: ...' exit 1 via Run.main's generic handler | not-exercised | coder is not lane A; see diff.txt |

### rf2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify-fix-wave-2", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R2-1 fixed: reviewer's scenario (user caps + 429 hold, then trailing-comma hand-edit): before/after/response/challenge all raise ValueError '<path> is not valid JSON (...); fix or delete it', file byte-identical, nothing slept | pass | `rf2-verifier/probe_rf2v.txt` |
| R2-1: after fixing the typo the 429 hold is still honoured (before() waited 136.7 s, was 0.0 s in r2-review probe) | pass | `rf2-verifier/probe_rf2v.txt` |
| R2-1: empty pacing.json is still fresh state (before() -> 0, file rewritten as valid JSON) | pass | `rf2-verifier/probe_rf2v.txt` |
| R2-1 unit tests present and passing (test_empty_state_file_is_fresh_state, test_invalid_state_file_raises_and_is_kept) | pass | `rf2-verifier/unit_r2_tests.txt` |
| fix touches only pace.py JSON-parse branch and test_pace.py; no CDP method added | pass | `rf2-verifier/fix_diff.txt` |
| unit regression: cd abx && uv run pytest -q (189 passed) | pass | `rf2-verifier/unit_pytest.txt` |
| integration stealth-check/t_abx.py | not-exercised | No browser behaviour changed in this fix wave (fix_diff.txt: only the invalid-JSON branch of Pacer._state plus unit tests); integration is lane A only and the r1-verifier integration run still stands. |

### r3-review — code-reviewer round 3

gate: `{"gate": "pass-with-fixes", "stage": "issue-12-review", "round": 3, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration re-run by reviewer"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at fb5de27: 189 passed | pass | `r3-review/unit.txt` |
| no CDP method string added in the abx/abx diff | pass | `r3-review/no-new-cdp.txt` |
| evidence proves the change: actions.jsonl rows cap1/cap2 cap null, cap3 waited_s 16.364 cap '2/30s'; verifier integration lines 37-38 PASS (stderr 'paced: waiting 24.2s (cap 2 per 30s on ::1)', server sees /cap3 30.02 s after /cap1); the only integration FAILs are the 3 focus checks marked NOT EXERCISED (screen locked) | pass | `r3-review/../r1-verifier/integration.txt` |
| R2-1 closed: a typo'd pacing.json raises and is kept (file untouched, nothing slept) | pass | `r3-review/../rf2-verifier/probe_rf2v.txt` |
| probe: agent-facing message for a typo'd pacing.json, and the effect of following it | pass | `r3-review/probe_r3.txt` |
| integration re-run by reviewer | not-exercised | only lane A runs integration; no browser-behaviour change since the r1-verifier run (fix waves: SKILL.md text and the invalid-JSON branch of Pacer._state) |

Findings:
- **R3-1** (should-fix) The R2-1 fix changed behaviour: with a typo in pacing.json every paced act on every site now fails with 'error: ValueError: ~/.abx/pacing.json is not valid JSON (...); fix or delete it' (cli.py:110 passes it straight to the agent). The reader of that line is the agent, and SKILL.md says nothing about this error (its only pacing.json text says 'don't raise them yourself'). The message's easy path, 'delete it', erases the user's caps and any 429/503 hold, so the next act on a held site goes at once: the early retry D12 and R2-1 guard against, now prompted by abx itself. CONTRACT.md (the interface spec) also does not state the new invalid-file behaviour that test_invalid_state_file_raises_and_is_kept asserts. — probe_r3.txt: '2. before(\'other-site.org\') -> ValueError: <tmp>/pacing.json is not valid JSON (...); fix or delete it' and '3. after deleting as told: before(\'example.com\') waited 0 s (hold was ~120 s; caps gone)'; docs-grep.txt shows no SKILL.md/CONTRACT.md text for the error
