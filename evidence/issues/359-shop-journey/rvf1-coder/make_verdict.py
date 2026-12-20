import json
from pathlib import Path

out = Path(__file__).with_name("verdict.json")
v = {
    "stage": "06-code",
    "round": 3,
    "role": "coder",
    "model": "claude-opus-5-5",
    "inputs_read": [
        "pstack poteto-mode worker.md, SKILL.md, playbooks/feature.md, docs/harness/claude-code.md; principle leaves laziness-protocol, subtract-before-you-add, fix-root-causes, test-behavior-not-implementation; no-comments",
        "dev-skills/devel-workflow/SKILL.md, references/roles.md, references/verdict.schema.json, scripts/report.py; dev-skills/crisp-writing/SKILL.md",
        "gh issue view 359; gh pr view 410 (body); gh issue list --search ALL_CHECKS (open issue #374 asks for checks looked up by name); gh issue view 340 (last comment)",
        "evidence/issues/359-shop-journey/REPORT.md, r1-review/verdict.json, r1-review/merge-main.txt, r2-verifier/verdict.json, r2-verifier/prev_then_popup.py, r1-coder/run_check.py",
        "git diff 72bf2f98 origin/main -- stealth-check/t_abx.py (main's #312 and #336 checks at ALL_CHECKS 258 to 260); DECISIONS.md conflict region; stealth-check/t_abx.py check_shop, fail_unreported, record",
    ],
    "checks": [
        {"name": "full unit suite after `git merge origin/main` (2f200b32), at merge commit ea00e946, macOS: 1027 passed, exit 0",
         "result": "pass", "evidence": "rebased-tests.txt"},
        {"name": "integration t_abx.py at ea00e946, lane A2 (CDP 9350, web 8871), screen locked: 261 PASS, 1 FAIL, 12 not exercised, exit 1. The FAIL (line 206) is the #34 wait-tab check: the server logged no GET for /waitpopup.html?popup=1 (it/headers.jsonl), the same shape as R2-N1. The shop check and then the wait-tab check, repeated 3 times on the same lane at ea00e946, pass 3 of 3 (flake34-repeats.txt), so it is a flake by the workflow's rule; commented on #340",
         "result": "pass", "evidence": "integration.txt"},
        {"name": "issue proof at ea00e946: shop checks 261 to 264 PASS (integration.txt lines 202-205): in 2 of 2 fresh loads every command exits 0, the counts read 60, 30, 20, 20, 16, 12, 12, 12 and the last click prints url=http://127.0.0.1:8871/shop/product.html?id=37; no request for shop/cart.html before the one Add to cart click; one open per run in actions.jsonl and every url change from a click, press or select; B5, A11 and B3 (lines 239, 245, 246) each list shop/index.html twice, shop/product.html twice and shop/cart.html once",
         "result": "pass", "evidence": "integration.txt"},
        {"name": "RV1 renumbering at ea00e946: each ALL_CHECKS label from 258 to 264 gets exactly one result line, under its own check's tag (258 #312, 259 and 260 #336, 261 to 264 #359 shop journey); 265 labels, none never reported, no `not reported` FAIL; label 70 reports twice, as it does on main (#336 r2-verifier run)",
         "result": "pass", "evidence": "labels.txt"},
        {"name": "tests-changed since tests commit cab03eb7: the branch's own commits change one test line (caf4b711, --clear; ruled accepted by the r2 verifier in DECISIONS.md); the merge commit ea00e946's remerge diff resolves the ALL_CHECKS conflict with main's three labels first, unchanged, and changes 4 lines of check_shop (ALL_CHECKS[258..261] to [261..264]), which need this round's verifier's ruling (recorded in DECISIONS.md); nothing under abx/tests changes; against origin/main the branch adds 91 lines to t_abx.py and removes none, and abx/ and server.py match main",
         "result": "pass", "evidence": "tests-changed.txt"},
        {"name": "focus and frontmost checks, and the prerender check, of the integration run (12 lines: 7, 222, 226, 279, 289-296)",
         "result": "not-exercised",
         "evidence": "screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt; flake34-repeats.txt headers)"},
    ],
    "findings": [],
    "summary": (
        "RV1 fixed: merged origin/main, which had moved on to 2f200b32 since the review. Main now holds three new labels "
        "at ALL_CHECKS 258 to 260 (#312 at b9638e64, #336 at 2f200b32), so the shop checks move to 261 to 264, not the "
        "259 to 262 the review named. The resolution keeps main's labels first and the shop's after, and keeps both "
        "DECISIONS.md sections (main's first) plus one new entry recording the renumbering; resolve.py does it. The "
        "four renumbered lines need this round's verifier's ruling. Each label 258 to 264 reports once under its own "
        "tag in the full run (labels.txt). RV2 fixed: REPORT.md names the new base and merge commit, says the --clear "
        "line was ruled accepted by the r2 verifier, adds the r2 runs and the r1-review and rvf1-coder tables "
        "(report.py), and marks earlier rounds' files as using the old check numbers; the PR body says the same. "
        "Unit suite 1027 passed after the merge. The full run's one FAIL is the #34 wait-tab check (main has it, "
        "#149); 3 of 3 repeats pass, so it is a flake, commented on #340. Left open: review nit RV3 (check 261's "
        "label omits --clear) and r2 nit R2-N1. The root cause of RV1, positional ALL_CHECKS indices, is open issue "
        "#374. No comment lines added, so no Comment Sicko run; this agent has no Agent tool to spawn one."
    ),
}
out.write_text(json.dumps(v, indent=1) + "\n")
