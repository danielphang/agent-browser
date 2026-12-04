# Evidence index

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
