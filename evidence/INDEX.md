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
| L3-P1 | Update PR branches with `git merge origin/main` + plain push, never rebase/force-push | accept-with-changes | 3 `--force-with-lease` pushes refused (#44, #91, #65) while the same command passed for #57/#69: classifier not deterministic. Squash merges keep merge commits off main. Change: tests-untouched diff now uses `--first-parent --no-merges` plus `--remerge-diff` per merge; fetch/merge/push as standalone commands | yes (skill/poteto-self-repair) |
| L3-P2 | Scan filer reuses rediscovered open issues instead of dropping them | accept-with-changes | Loop 3 filed 38 follow-ups that scan dedup would never work. Change: skip issues labelled needs-user/blocked or with an open PR, comment new evidence instead of filing, and the script skips issues already attempted this run | yes |
| L3-P3 | Skip needs-user issues mechanically | accept-with-changes | #49 and #98 were planned in despite `needs-user` (labelled before the loop). Prose rule already failed; lane items now carry `labels`, the script refuses to start without them and skips needs-user/blocked (`skipped-label`) | yes |
| L3-D1 | (orchestrator) No A/B lane split (pstack vs plain) for loop 4 | declined | User asked for poteto-agent as base workers; lanes A/B take different file types so are not comparable. Loop 4 is a before/after against loop 1 (src/tests/docs, evidence/ excluded), not a controlled experiment; scan mode and L3-P1..P3 also differ | recorded |
| L3-D2 | (orchestrator) Loop 4 runs every role as `pstack:poteto-agent` (worker.md first, principle leaves per role) | user request | Reviewed by a separate session; its 5 findings (Severity vs worker.md, no-comments moved to coder, one 40-line PR body rule, logged empty scanners, pstack preflight) fixed in 9a15f93 | yes |
| L5-P1 | Second browser lane A2 with its own ports (trial) | accept-with-changes (independent Fable reviewer) | Loop 4: lane A ran 307 agents over 101.2 agent-hours while lane B sat idle from hour 5.3 of 103; only `CDP_PORT` was fixed, so lane A ran serially. Changes: `t_abx.py` reads `ABX_IT_CDP_PORT`/`ABX_IT_WEB_PORT`/`ABX_IT_BASE` and refuses forbidden ports and real-profile scratch folders; disjoint port ranges per lane; A2 only for issues on files disjoint from lane A, page.py/cli.py stay in lane A; load average saved per integration run; an unexplained FAIL is repeated 3 times, 0 of 3 failing is a flake commented on #340. Success measures: wall-hours per counted attempt at least 30% below loop 4's; zero `SETUP ERROR: port` lines; at most 2 flake comments on #340; no PR drafted at the verify cap on a check that passes when repeated; nothing listening on 9335 or 9350 afterwards. Otherwise revert to a serial lane A | yes (skills/lane-a2, `evidence/skills-lane-a2/REPORT.md`) |
| L6-P1 | Lane A2 trial, result of L5-P1 | accept-with-changes (independent Fable reviewer): keep A2 for loop 6 although L5-P1 said to revert | Three of L5-P1's five measures failed: 2.36 h per attempt (loop 4: 2.02-2.10), 32 flake comments, one Chrome left on 9335. None traces to A2: runs got slower (integration median 19.5 to 41.5 min, unit suite 74 to 261 s), 26 comments are the #149 check, and lane A leaked the Chrome. The two lanes did 165.2 agent-hours in 106.4 h. New measures for loop 6: wall-clock at most 70% of A plus A2 agent-hours; no run ended by a port in the other lane's range; at most 10 flake reports; no PR drafted or left open on a check that passes when repeated; nothing listening on 9335-9359, 8771-8799 or 8871-8899 after the wrap-up. Otherwise revert to a serial lane A | yes (PR skills/loop5-learning) |
| L6-P2 | Let a PR merge over a blocking finding when the difference from main is fail-safe | advisory only (independent Fable reviewer: yes, narrowly) | #234, #255 and #406 stopped on side cases. Suggested test: same exit code, same element or none pressed, same value and URL, so only time or refusal wording differs. #234 passes it, #406 does not, #255 depends on accepting 6-8 wheel events before a refusal | no: the owner decides |
| L6-P3 | Look checks up by name (#374) before any lane starts | accept-with-changes (independent Fable reviewer) | #302 and #91 stopped only on a check-number collision; agents on 16 of 46 issues renumbered checks. Adds a `prep` phase; both PRs become carries | yes (same PR) |
| L6-P4 | Known flakes | accept-with-changes (independent Fable reviewer) | Keep the 3 repeats, since they separate a regression from the flake; report on the check's own issue, no longer on #340. Fix #149 first in loop 6 | yes (same PR) |
| L6-P5 | Run unit tests in parallel | accept-with-changes (independent Fable reviewer) | `pytest -n 12`: 1,192 passed in 58 s against 261 s serial. A serial rerun decides any failure | yes (same PR) |
| L6-P6 | Stop leftover processes | accept-with-changes (independent Fable reviewer) | A Chrome held 9335 for 4.5 h and a server from 5 December held 8797. Each agent stops what it started; preflight and wrap-up sweep the lanes' ports | yes (same PR) |
| L6-X1 | Fix-wave coders skip the full integration run (trial) | proposed by the reviewer, accepted by the orchestrator | Those coders made 38 full runs (20.7 h), each followed by a verifier's full run. Measure: no PR left open on an integration check that a fix wave broke; otherwise revert | yes (same PR) |
| L6-X2 | Planning figure: 4 agent-hours per browser issue | proposed by the reviewer, accepted by the orchestrator | The old figure was 25 min per issue; loop 5 measured 3.93 agent-hours per browser attempt | yes (same PR) |
| L6-O1 | Merge over one main-does-better finding when the branch ends as main does | owner decision, 2026-12-25, after L6-P2's advice and a second opinion (Opus); accept-with-changes (independent Opus reviewer, who wrote the rule text) | Applies when it is the PR's only blocking finding and falls under no other class. Both runs must show the same exit code, `url=`, field values and pressed element, no false line, no extra input event, and at most 10 s more time. Once per PR. #234 qualifies after a rework onto current code; #255 and #406 get a fix wave first | yes (the PR that adds this row) |
| L6-O2 | Nits stay in `REPORT.md` and go into no issue | owner decision, 2026-12-25; accept-with-changes (independent Opus reviewer) | 74 of about 175 open issues were follow-ups that mostly listed nits. Reviewer's changes: two rules still sent nits to issues, and `report.py` left nits out of the report. The orchestrator added one exemption, which the reviewer accepted: focus checks a locked screen forces need no follow-up issue, since the loop already files one needs-user issue for them | yes (same PR) |
| L6-O3 | Raw evidence out of git (#111) | owner decision, 2026-12-25; accept-with-changes (independent Opus reviewer) | `evidence/` held 1,410 MB in 13,642 files, and PR #234's diff is over GitHub's 300-file limit. `slim.py` moves round subfolders and files over 100 KB to `<main checkout>-evidence/` and cuts logs over 60 lines to excerpts; `gate.py` follows `MANIFEST.tsv` by size and sha256. Reviewer's changes, each from a reproduced failure: keep both raw files when two worktrees write the same path, write the manifest row before moving a file, refuse any folder that is not one issue folder, keep verdicts and `.md` files at any depth, and make `--check` fail on uncommitted files and on missing raw files | yes (same PR; the old trees in the PR after it) |
| L7-P1 | A should-fix left by review round 2 got no fix wave | accept-with-changes (independent Opus reviewer, after loop 6) | The script runs two reviewer rounds and told the gatekeeper the cap was not reached, so PR #480 (#374) stayed open on one should-fix. That finding now counts as at the cap: the PR merges with one follow-up issue. The gatekeeper itself fixes a should-fix that only `REPORT.md` or the PR body needs. A third fix wave was denied, since no reviewer would read its code | yes (the PR that adds this row) |
| L7-P2 | An issue that adds a `t_abx.py` check goes to lane A | accept (independent Opus reviewer) | #475 ran on the no-browser lane and added two integration checks that lane cannot run; the PR merged with follow-up #485 | yes (same PR) |
| L7-P3 | Briefs name a deleted file and leave out `--only` | accept (independent Opus reviewer) | `stealth-check/t_profiles.py` went with #460; #456 added `t_abx.py --only check_<name>` (#489, #483) | yes (same PR) |
| L7-P4 | Flake repeats | accept-with-changes (independent Opus reviewer) | The rule said "the same command", and the #461 verifier repeated the failed `strip` check with `--only`. The rule now names that command. Denied: a comparable-load rule (the failure came at load 3.3, the passing repeats at 10.2 to 10.9) and a clean full run before merge (the coder's run at the same code had 0 FAIL) | yes (same PR) |
| L7-P5 | Measure a baseline twice before a numeric pass rule on agent runs | deny (independent Opus reviewer) | #462's coder followed the issue's own Done-when (draft PR with the numbers) and had measured a second baseline. Widening a margin would let an agent loosen a check the owner set | no |
| L7-P6 | A design note rejected a second time | accept-with-changes (independent Opus reviewer) | #104's note was rejected in loops 4 and 6, and the loop-6 review asks for a ruling before code. The issue gets `needs-user` with the reviewer's question quoted. No rule for abandoned PRs: loop 6 was #180's first abandonment | yes (same PR) |
| L7-X1 | Lane briefs say which prep items did not merge | proposed by the reviewer, accepted by the orchestrator | Three lane hints said #374 had merged while PR #480 was open; agents spent rounds correcting that, and #72 added a test that turns redundant when #480 merges | yes (same PR) |
| L7-X2 | A round-1 coder that returns `blocked` comments on the issue and labels it | proposed by the reviewer, accepted by the orchestrator | No gatekeeper runs on that path, so #462 had no comment and no label, and the next loop would have carried draft PR #494 | yes (same PR) |
| L7-T | Loop 6 trials | keep all four (independent Opus reviewer) | L6-X1: 15 fix-wave coders made no full integration run (174 min in total, against 38 runs and 20.7 h in loop 5), and the 10 verifier full runs after code-changing fix waves show 0 FAIL. L6-O1: used once, on #171 row M, as written. L6-O2: none of the 9 issues filed in loop 6 lists a nit. L6-O3: `slim.py --check` exits 0 on main and on the four open branches | no change |

## Burn-down loop 3 (2026-12-05)
Per-issue evidence: `evidence/issues/<N>-*/` (REPORT.md, gates.txt). Main after the loop: `ec71a42`, unit suite 474 passed.
Screen locked: focus checks not-exercised in every merged PR → #158 (one unlocked `t_abx.py` run on main).
| issue | PR | outcome | gatekeeper spot-check | next |
|---|---|---|---|---|
| #15 | #69 | merged (9f1bb39) | REPORT.md diffed vs live PR body; gate.py re-run on all 9 verdicts | #158 |
| #17 | #44 | merge refused (push refused) | gate.py re-run on 3 verdicts, all pass; rebased tests 194 passed | rebase + push, then merge (loop 4) |
| #12 | #57 | merged with follow-up (0fecf9a) | r3-review gate pass-with-fixes (R3-1 should-fix); rebased tests 220 passed | follow-up R3-1; #158 |
| #66 | #89 | merged (cb442d8) | `type` on StaticText ref exits 1 on branch and main 2ce2794 | #158 |
| #42 | #88 | merged with follow-up (a29aa5b) | case 1: branch refuses "covered by dialog", main hits #124 TypeError | follow-up; #158 |
| #104 | #128 | abandoned (loop cap) | gap2-branch.txt: false "scrolled: 0px (at bottom)" at 2918/11470 (R3-V1 blocking) | closed shadow root case; redesign |
| #34 | #129 | merged (1121ed6) | repro-branch.txt: `new tab:` surfaces on next snapshot after wait | — |
| #105 | #133 | merged | it-branch transcript: typed date/checkbox/password values shown | #158 |
| #1 | #35 | merged (7ef6733) | regression_table: carousel 2.11 s vs main 20.33 s timeout; main-better rows are flagged trade-offs | — |
| #3 | #37 | merged with follow-up (6551031) | integration.txt 52-55: open dialog listed first, survives --max 2000 | #138; #158 |
| #49 | — | blocked | — (needs unlocked screen + capture) | needs-user |
| #6 | #48 | merged with follow-up | gate.py re-run on 14 verdicts; raw files match | follow-up; #158 |
| #98 | — | blocked | — (needs unlocked screen) | needs-user |
| #72 | #91 | merge refused (push refused) | integration.txt:80 PASS C13; red and mutation runs FAIL loc None | rebase + push, then merge (loop 4) |
| #81 | #84 | merged (a1c5edc) | branch 74 PASS 0 FAIL 3 not exercised; main 3 FAIL exit 1 | #158 |
| #64 | #99 | merged (62fcc99) | proof-default.txt: SCRATCH resolves to `<gettempdir>/abx-it`, override wins | #158 |
| #106 | #144 | merged with follow-up (1e7ef28) | it-branch.txt 78 PASS 0 FAIL, four #106 PASS lines | #146; #158 (touches focus) |
| #7 | #45 | merged (0895963) | e2e-head.txt Part O hover 4/4; Part N 3 landed 3 refused, 0 wrong | #158 |
| #9 | #101 | merged with follow-up | integration.txt 73-76: 4 frames PASS; 86 PASS 0 FAIL | #148; #158 (touches focus) |
| #11 | #54 | merged (c0a39d4) | e2e-branch.txt E1: alert/confirm/prompt exit 0 with dialog: lines | #150; #158 (touches focus) |
| #2 | #41 | merged with follow-up | unit 473 passed; code unchanged since bd25251; mutant check read | #151; #158 |
| #8 | #65 | left open (should-fix R2-1; push refused) | integration-upload 28/28 passed | fix R2-1, push (loop 4) |
| #14 | #59 | merged (aac9ab1) | pytest 474 passed; tests untouched; screen-state loginwindow | #153; #158 |
| #73 | #93 | merged with follow-up (6137f0d) | integration 67-68: png = inner 1200x1459; probe click PASS | follow-up; #158 |
| #62 | #97 | merged | rv1-check: TELLS A4 row reads latest row only, cites A12 | #157; #158 |
| #108 | #113 | merged (209e643) | transcript: `click` on StaticText ref exits 1 "not clickable" | #158 |
| #107 | #115 | merged with follow-up | `snapshot --find far` finds e36; click lands | follow-up; #158 |
| #109 | #118 | merged with follow-up | main 0 vs branch 2 "site notes:" lines; diff-exit=0 | follow-up; #158 (touches focus) |
| #29 | #87 | merged (2ce2794) | cron-replay: README:95 recipe under `env -i` runs `abx --help` | #158 |
| #110 | #121 | merged (a01f33e) | r1-check: DECISIONS.md:233 cites #111 (open), matches PR body | #158 |

Refused commands (permission system; recorded, not routed around):
- `git -C /Users/dphang/dev/agent-browser-wt/issue-17 push --force-with-lease origin issue/17-pacing-check` (#17 / PR #44)
- `cd …/agent-browser-wt/issue-72 && git fetch origin && git rebase origin/main … && git push --force-with-lease origin issue/72-probe-key-location` (#72 / PR #91)
- `git push --force-with-lease origin issue/8-file-upload` from `…/agent-browser-wt/issue-8`, chained after `git fetch -q origin && git rev-parse --short origin/issue/8-file-upload` (#8 / PR #65)

## Burn-down loop 5 (2026-12-22)
Per-issue evidence: `evidence/issues/<N>-*/` (REPORT.md, gates.txt). Main after the loop: `8118f244`, unit suite 1192 passed.
Outcomes: 38 merged (5 of them with a follow-up issue), 7 left open, 1 abandoned. Focus checks were not exercised in the 38 merged PRs → #453 (one unlocked `t_abx.py` run on main).
pstack folder: `/Users/dphang/.claude/plugins/cache/cursor-plugins/pstack/0.15.51`. Scanners that returned nothing: none.
| issue | PR | outcome | gatekeeper spot-check | next |
|---|---|---|---|---|
| #279 | #302 | left open, ready (main moved; the merge renumbers a check index, which needs a verifier ruling) | gate.py re-run on all 6 verdicts: 4 pass, 2 pass-with-fixes | merge origin/main, verifier rules the index change (GK5-1) |
| #345 | #369 | merged (3ca93db0) | mutation-rates.txt: 0/300 failures on the shipped `settle(nav_s=1.5)` | #372; #453 |
| #346 | #373 | merged (dd3b3f3b) | integration.txt 170-172: three range checks PASS, 25 of 25 runs | #453 |
| #350 | #375 | merged with follow-up (84774172) | r2-verifier integration.txt: the four `tabs` lines match the verdict | #377; #453 |
| #235 | #333 | merged (149e4ccf) | r4-verifier integration.txt: 227 PASS, 0 FAIL; lines 194-197 pass | #378; #453 (touches focus) |
| #175 | #193 | merged (4b17a7a6) | r4-verifier flows.txt: click-home main 139 s, branch 270 s with the streak kept | #382; #453 |
| #273 | #291 | merged (c83809f4) | code-unchanged.txt empty; review2 unit 893 passed | #385; #453 |
| #146 | #232 | merged (ee5afb3d) | main-vs-branch.txt R.0-R.2: the prefix run prints a cached HTTP 404, the branch prints none | #387; #453 (touches focus) |
| #180 | #255 | left open, draft (blocking RVV1-1) | repro: branch `covered by section`, main `not clickable (hidden)` | fix RVV1-1 (clip or clip-path on the target or an ancestor) |
| #17 | #44 | merged (7b34b0c6) | r4-verifier integration.txt 136-137: both pacing rows PASS | #398; #453 |
| #171 | #234 | left open, draft (blocking RV4-1) | spa-guard replace runs: main 1.11-1.20 s, branch 10.26-10.30 s | fix RV4-1 (`back` on an SPA whose popstate calls replaceState) |
| #181 | #258 | merged (6d55cbdd) | integration.txt 132-141 PASS; the one FAIL is the #34 wait-popup check | #402; #453 |
| #165 | #208 | left open, draft (blocking R4-B1) | samename-HEAD.txt: three image or link cards, all exit 0 `ok` | fix R4-B1 (same-name exemption compares innerText, which leaves out images) |
| #311 | #406 | left open, draft (blocking R311-r2-1) | r2-verifier integration.txt: 253 PASS, 0 FAIL | fix R311-r2-1 (a 24-hour time typed into a 12-hour time field) |
| #312 | #411 | merged (b9638e64) | main-vs-branch.txt: main prints ok, branch exits 1 "date or time field shows no part" | #453 |
| #336 | #414 | merged with follow-up (2f200b32) | integration.txt 224-225: both #336 checks PASS | #416; #453 (touches focus) |
| #334 | #417 | merged (af9ed17a) | integration.txt 223: back while loading PASS; 259 PASS, 0 FAIL | #453 (touches focus) |
| #228 | #419 | merged (cb1bcdd0) | calls.txt: 12 calls of each on the branch, 11 on main, 13 with the caret in a chip | #420; #453 |
| #309 | #422 | merged with follow-up (267cad53) | unit.txt 1047 passed; tests-diff empty since 910bdf48 | #424; #453 (touches focus) |
| #327 | #427 | abandoned, draft (blocking V327R3-1 at the verify cap) | PO-plain-48 run 1: branch modal=0 page=600, main modal=600 | POSTMORTEM.md in the evidence folder |
| #301 | #430 | merged (17418195) | integration.txt: 283 PASS, 0 FAIL; lines 165-168 are the four Done-when checks | #431 #432; #453 |
| #355 | #433 | left open, draft (blocking R355-r2-1) | latency2: big link 67.00-83.70 ms on the branch, 0.50-1.70 ms on main | fix R355-r2-1 (press note delays the page's pointerdown handlers) |
| #348 | #435 | merged (102a57a0) | url-start.txt: end_minus_push 38, 43 and 107 ms, exit 0 | #436; #453 |
| #351 | #438 | merged (260204a3) | tests-diff.txt empty; the #34 wait-popup check passes 3 of 3 alone (flake) | #439; #453 |
| #353 | #440 | merged (70db86eb) | integration.txt: 293 PASS, 0 FAIL; checks 294-296 PASS | #443; #453 |
| #354 | #444 | merged (9d4d943a) | integration.txt 227-228 `PASS grid rows`; 295 PASS, 0 FAIL | #445; #453 |
| #349 | #446 | merged (d2c53a0c) | integration.txt 229-232: checks 299-302 PASS, waits end 37-365 ms after the change | #449; #453 |
| #347 | #450 | merged (8118f244) | integration.txt 220-228: nine drag checks PASS; 308 PASS, 0 FAIL | #452; #453 |
| #72 | #91 | left open, draft (blocking G5-1) | integration.txt 201: all four left modifiers at location 1 (C13) | verifier rules the C13 move to [222] (G5-1); #374 removes these index moves |
| #270 | #376 | merged (5d0b1f89) | analysis-merged-scratch.txt: 90 'not reported' FAIL rows, the 34 removed functions | #380; #453 |
| #271 | #381 | merged (b99fa780) | repro: the old pattern matched 13 processes, the new one only the browser pid | #383; #453 |
| #307 | #386 | merged (31d5d8b6) | main-vs-branch.txt: main 229 PASS / 1 FAIL, branch 230 PASS / 0 FAIL | #453 |
| #209 | #390 | merged (7d09915b) | repro-live.txt: main 8 FAIL, branch 0 of 36 | #391; #453 |
| #140 | #392 | merged (3e1bed13) | rvf1 unit.txt 915 passed; tests-since-ruling diff identical to the ruling | #453 |
| #364 | #394 | merged (68cbe694) | loadavg.txt matches the V1 claim; t_abx.txt 230 PASS | #397; #453 |
| #363 | #399 | merged (d5b01e16) | unit 919 passed; settings checks PASS with wait 0.12-0.14 s | #437; #453 |
| #360 | #400 | merged (d7a31a78) | integration.txt 177-179: three press checks PASS | #401; #453 |
| #358 | #403 | merged (319c655c) | r358-1.txt: 3 runs, all 15 exits 0, gridcell e219 with button e220 | #404; #453 |
| #362 | #405 | merged with follow-up (72bf2f98) | integration.txt 194-197: checks 254-257 PASS | #407; #453 |
| #359 | #410 | merged (401d9d0d) | integration.txt 199-202 shop checks PASS; 262 PASS, 0 FAIL | #453 |
| #356 | #418 | merged (a47d5775) | integration.txt 203-206 autocomplete PASS; 267 PASS, 0 FAIL | #421; #453 |
| #357 | #423 | merged with follow-up (ea107988) | integration.txt 212-215 slider PASS; 275 PASS, 0 FAIL | #426; #453 |
| #361 | #428 | merged (995b2111) | integration.txt 236-239: 278, 279 and 281 PASS, 280 not exercised | #429; #453 |
| #201 | #366 | merged (a70bcc17) | suite-branch-m2.txt fails at test_cdp.py:226 (`assert 'N1' is None`) | #453 |
| #197 | #367 | merged (e1c12349) | cases.txt: branch and main pass, b4c1679-drift fails | #453 |
| #313 | #368 | merged (2c4ac472) | unit.txt 771 passed; tests-untouched log empty | #370 #371; #453 |

Refused commands: none.

## Burn-down loop 6 (2026-12-27)
Per-issue evidence: `evidence/issues/<N>-*/` (REPORT.md, gates.txt). Main after the loop: `6e1efffc`, unit suite 1403 passed.
Outcomes: 11 merged (1 of them with a follow-up issue), 1 left open, 1 abandoned, 2 blocked. Focus checks were not exercised in the 11 merged PRs → #496 (one unlocked `t_abx.py` run on main).
pstack folder: `/Users/dphang/.claude/plugins/cache/cursor-plugins/pstack/0.15.51`. Scanners that returned nothing: none.
| issue | PR | outcome | gatekeeper spot-check | next |
|---|---|---|---|---|
| #149 | #479 | merged (5aee27ca) | rvf1-verifier integration.txt sha256 matches MANIFEST.tsv; 308 PASS, 0 FAIL | #496 |
| #374 | #480 | left open, ready (should-fix R2-1) | r2-review unlisted-call.txt: an unlisted check() call passes; main raises IndexError | fix R2-1 (a check() name missing from ALL_CHECKS passes both name tests) |
| #456 | #482 | merged (8cd9cdc3) | rvf1-verifier integration.txt: 308 PASS, 0 FAIL; all 23 not exercised are screen locked | #496 |
| #461 | #486 | merged (6ce90c93) | r1-verifier integration.txt line 39: the strip FAIL; 0 FAIL in each of strip-repeat-1/2/3.txt (flake) | #487; #496 |
| #460 | #488 | merged (c47404ed) | r2-verifier compare.txt: case 10 same on both; case 10b's false warning only on main | #489; #496 (touches focus) |
| #279 | #302 | merged (0594742b) | rvf1-verifier2 and r2-review2 unit.txt: 1200 passed, exit 0 | #496 |
| #72 | #91 | merged (6d416c4f) | r4-verifier name-counts.txt: C13 at [306] PASS, all four modifiers at location 1 | #496 |
| #171 | #234 | merged (aa8e74bc) | r5-verifier integration.txt line 1893: 306 PASS, 0 FAIL | #496 |
| #180 | #255 | abandoned, draft (blocking R5V-1 at the loop cap) | r5-verifier main-vs-branch.txt rows MF1, MM1, MC1 | POSTMORTEM.md on branch `issue/180-hidden-guard-visible-controls` |
| #311 | #406 | merged (1c372381) | r4-verifier main-vs-branch.txt: no case where main is right more often | #496 |
| #412 | #491 | merged (53f51f9d) | rvf1-verifier helper-identity.txt: both identical; negative control DIFFERENT | #496 |
| #104 | — | blocked (design note gate fail) | gate.py re-run on r6-design-review: exit 20, 2 blocking, 3 should-fix | new design note |
| #116 | #493 | merged (6e1efffc) | r2-verifier integration.txt is the run all three later verdicts cite | #496 |
| #462 | #494 | blocked, draft (command-count rule fails after two restore rounds) | — | #495 |
| #475 | #484 | merged with follow-up (e6012517) | r2-verifier replay-r2-summary.txt: 8 shared checks, none differ | #485; #496 |

Refused commands: none.
