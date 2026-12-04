# Evidence index
Walkthrough artifact (updated every loop): https://claude.ai/artifact/NVEgykTCXDxc3rPY8o6Y5x

One line per stage round, written by the orchestrator after spot-checking the raw files.
| # | stage | round | verdict | orchestrator spot-check | next |
|---|---|---|---|---|---|
| 00 | design spike (raw CDP) | — | PASS | spike output reproduced in DECISIONS/DESIGN-abx.md; raw: `00-spike/` | design review |
| 01 | design review | r1 | FAIL (3 blockers) | redirect to ezlinksgolf.com re-checked by curl (`spotcheck-redirect.txt`); target=_blank confirmed in `site/home.html` | v2 |
| 01 | design review | r2 | NOT CONVERGED, no blockers | 9 edits applied verbatim, checked by assert-replace script | close design (v2.1) → test-writer |
| 02 | tests | r1 | PASS (red for right reason) | read pytest-red (exit 2, import errors), pytest-reference (allowlist catches planted Runtime.enable), integration-red (43 FAIL) | design v2.2 (F1/F2) + 1 gating test added → coder |
| 03 | code | r1 | PASS per coder (106 unit, 44/44 integration) | read pytest.txt (106 passed, exit 0) + integration.txt (44 PASS, exit 0). Screen was LOCKED (frontmost=loginwindow, re-confirmed by orchestrator) → 3 focus checks vacuous; t_abx.py now fails focus checks when locked | verifier (focus checks deferred until unlocked) |
| 03 | verify | r1 | FAIL (blocker: focus restore dead code) | confirmed lsappinfo format from my own earlier output; read defects list | coder r2 with 9 fixes |
| 03 | code | r2 | 109 unit pass; integration 39/44 (5 = locked-screen filter) | read raw files; 2 of 5 "not exercised" were my over-broad filter (C12 progFocus=0, B5 0 hidden/unfocused are valid) → narrowed to front-app checks only (3) | verifier r2 |
| 03 | verify | r2 | PARTIAL (1 regression, 1 new guard hole) | read d9 + d3 raw files | coder r3 (final round) |
| 03 | code | r3 | 110 unit; 41/44 (3 front-app not exercised) | read r1-after-fix (exit 0 ×3 runs), r2-shadow-guard (covered → refused, exit 1) | verifier r3 ∥ code review r1 |
| 04 | code review | r1 | CHANGES REQUESTED (3 bugs, 6 low, 6 simplify, 3 doc) | review.txt read in full; claims plausible vs code structure; dialog behaviour is reviewer's assumption → coder must reproduce | bundle with verify r3 → coder r4 |
| 03 | verify | r3 | PASS + 1 should-fix (closed-shadow overlay) | read d3-shadow.txt summary; decision: DOM.getNodeForLocation hit test (allowlist + test updated by orchestrator) | coder r4 = review fixes + hit test |
| 04 | code (review fixes) | r1 | 110 unit; 41/44 (3 locked); +41 lines (941→982) | read dialog-after-fix (exit 3 message) + hit-test files list | code review r2 ∥ verify r4 |
| 04 | code review | r2 | CHANGES REQUESTED | orchestrator ran opener check (openerId set for noopener) → deletion (a) chosen | wait verify r4, then coder |
| 04 | verify | r1 | FAIL (window adoption, 3/3) | matches review item 1 independently; decision (a) addresses it | coder: review r2 + verify fixes |
| 04 | code (review r2 fixes) | r2 | 110 unit; 41/44 (3 locked); 948 lines; two-agent repro 6/6 | orchestrator deleted test_pick_single_new_page_without_opener (DESIGN v2.4: openerId-only adoption) | coder removes dead orphan rule → final verify + review |
| 04 | code | r3 | 109 unit; 41/44 (3 locked); 942 lines | read pytest/integration raw | final review r3 ∥ verify r5 |
| 04 | code review | r3 | APPROVE | read review.txt summary | wait verify r5 → acceptance |
| 04 | verify | r2 (r5 overall) | PASS (focus not exercised) | read table; matches review APPROVE | acceptance r1 on real site |
| 05 | acceptance | r1 | PASS (check 11 letter-fail noted) | diffed transcript vs actions.jsonl; viewed 03/04 png; counted 29 times; scanned agent tool log | SKILL.md doc fixes; final report |
| 06 | SKILL.md doc fixes from acceptance notes | — | done (169 lines) | pytest still 109 pass; site notes renamed per host rule | final REPORT.md → user walkthrough |

## Burn-down loop 1 (2026-12-04, ~9 h, 156 agents, workflow run wf_abf7e154-dd6)
Per-issue evidence: `evidence/issues/<N>-*/` (REPORT.md, gates.txt); full outcomes in each PR description.
| issue | PR | outcome | orchestrator spot-check | next |
|---|---|---|---|---|
| #4 focus proof | #26 | merged | read r1-coder/integration.txt lines 9, 52, 54 (unlocked run, 44/44) | late-popup gap #32 |
| #5 CI | #25 | merged | — | CI failures → #79 |
| #18 #23 #24 docs | #27 #30 #31 | merged | gate.py re-run on all verifier verdicts (14 pass, 3 pass-with-fixes, 4 fail = drafts) | — |
| #10 non-ASCII | #51 | merged | read gates.txt | #52 #53 |
| #13 429 backoff | #56 | merged with 2 deferred review fixes | follow-up was refused by permissions; filed by orchestrator | #78 |
| #16 probes | #61 | merged | report.py run on its verdicts | — |
| #19 profiles | #63 | merged | — | — |
| #17 #12 #15 | #44 #57 #69 | ready; `gh pr merge` refused by permission classifier | — | loop 2 step 0 |
| #1 #3 #7 #6 #11 #14 #8 | #35 #37 #45 #48 #54 #59 #65 | draft at loop cap (failed checks) | Fable review: all 7 ended on failed checks, 5 never reviewed | loop 2 carry-over |
| #2 covering element | #41 | abandoned (blocking survived) | POSTMORTEM.md: design at fault | tier high or `blocked` |
| #9 iframes | — | not reached (cap 20) | — | loop 2 |
| #79 CI failures | #80 | merged (orchestrator fix) | job annotations: "not acquired by Runner"; ubuntu run 10 s green | — |
Screen locked for most of loop 1: focus checks not-exercised in every PR after #4 r1.

## Automated decisions
Workflow changes proposed by the orchestrator and decided by an independent reviewer (Fable 5.2, high effort, fresh
context, given the skill, run results and evidence). Full review: session transcript, 2026-12-04.
| id | proposed | decision | reason | applied |
|---|---|---|---|---|
| P1 | At the loop cap with only should-fix left, merge + file a follow-up issue instead of a draft | accept-with-changes | As written it would merge none of the 7 drafts (all had failed checks) and would merge regressions (#1, #3, #8) and unreviewed code. Needs a severity definition, reproductions as findings not checks, one reviewer pass, follow-up filed first | SKILL.md Gates: Severity + Merge rule |
| P2 | Issue filing / merging: grant permissions vs orchestrator files | accept: mix, mostly grant | `gh pr merge` refused on 3 of 12 identical calls (classifier not deterministic); orchestrator-only filing cost #14 a PR; but gatekeeper dedup cut 35 proposals to 18 → gatekeeper files, owner files trackers | `.claude/settings.json` allow rules for narrow `gh issue`/`gh pr` commands (user authorised granting); SKILL.md "Who files" |
| P3 | Screen-lock preflight: warn, never block | accept-with-changes | t_abx.py turns lock into FAIL + exit 1, so "green" needs interpreting; add screen-state.txt per round and an end-of-run needs-user issue for one unlocked run | SKILL.md project rules; issue filed for a NOT-EXERCISED status in t_abx.py |
| P4 | "Proceed, assess after, record" as the explicit default | accept-with-changes | Conflicting lines (ask once, design gate, never merge); add exceptions: skill/gate/settings changes, history rewrite on main, deleting unpushed work, permission refusals are recorded not routed around | SKILL.md "Proceed, assess after, record"; `--gated` replaces `--hands-off` |
| P5 | Loop 2: re-run 7 drafts + #9, cap 30 | accept-with-changes | Merge the 3 passing PRs first; carry-overs get ≤2 more rounds; #1/#2 only as tier high with a design note (or `blocked`); bugs before #9 | SKILL.md burn-down order; loop 2 script |
| P6 | CI on ubuntu, cancel superseded, paths-ignore, timeout | accept (merged #80) | paths-ignore runs CI if any changed path is not ignored (GitHub docs); 190 passed + 1 macOS-only safety test skipped on Linux → local macOS unit run stays the merge gate | SKILL.md merge rule (3) |
| X1 | (reviewer) Narrow verifier rounds ≥2 | accept | All 6 verify-capped PRs failed round 3 on a finding first raised in round 3 | SKILL.md Issue mode step 5 |
| X2 | (reviewer) Rule test changes in the round they happen, by the verifier | accept | #3, #6, #7 test changes left unruled; #12, #19 ruled inconsistently | SKILL.md Gates |
| X3 | (reviewer) Make REPORT.md mechanical | accept | #7 and #12 have no REPORT.md (Write refused for subagents) yet #12 was judged merge-ready | scripts/report.py; REPORT.md required to merge |
| X4 | Enforce squash-only merges in repo settings | proposed by reviewer | `gh api -X PATCH repos/...` refused by the permission classifier | not applied — user can switch off merge commits/rebase merges in GitHub settings |
