"""rf1 coder: write verdict.json. argv[1] = the integration check's name, argv[2] = its result."""
import json
import sys
from pathlib import Path

v = {
    "stage": "06-code",
    "round": 2,
    "role": "coder",
    "model": "claude-opus-5-5",
    "inputs_read": [
        "pstack poteto-mode worker.md, SKILL.md, playbooks/bug-fix.md, docs/harness/claude-code.md; principle leaves: laziness-protocol, subtract-before-you-add, fix-root-causes, test-behavior-not-implementation, no-comments",
        "dev-skills/devel-workflow/SKILL.md, references/roles.md, references/verdict.schema.json, scripts/report.py; dev-skills/crisp-writing/SKILL.md",
        "gh issue view 359 and 412 (bodies, no comments); gh pr view 410",
        "evidence/issues/359-shop-journey: INTENT.md, REPORT.md, r1-verifier/verdict.json, spinner-evidence.txt, repro-number.txt, main-vs-branch.txt, integration.txt lines 201-203, repro_number.py, spinner_evidence.py; r1-coder/run_check.py, tests-commit.txt",
        "stealth-check/t_abx.py (check_shop, abx, R, ENV, ROOT/ABX), stealth-check/www/shop/index.html (price fields, change handler)",
        "abx/abx/cli.py (cmd_type, --clear, main), abx/abx/human.py (click_point, clear_key_events), abx/abx/page.py (click_point call sites, imports)",
        "skills/browser/SKILL.md (type, --clear); DECISIONS.md (#209 coder and ruling entries for the format)",
    ],
    "checks": [
        {"name": "full unit suite at caf4b711: 1011 passed, exit 0", "result": "pass", "evidence": "unit.txt"},
        {"name": sys.argv[1], "result": sys.argv[2], "evidence": "integration.txt"},
        {"name": "issue proof, journey with the spin-button step forced (forced_shop.py runs check_shop with the Maximum price type's click on the field's spin-up arrow, dx 0.388, dy -0.238, in both runs; the page records a change to 1 at the click): the r1 head 3a214612 (git archive export) fails check 258 with change 1150, and the fix passes checks 258, 259, 260 and 261 with change 150", "result": "pass", "evidence": "forced-shop.txt"},
        {"name": "issue proof, 'the evidence lists every abx error met on the way; each defect gets its own issue': REPORT.md section 'abx errors met on the way' lists the number-field defect, cites #412 and its raw files", "result": "pass", "evidence": "../REPORT.md"},
        {"name": "tests-changed: since tests commit cab03eb7 the branch's own commits change one line of stealth-check/t_abx.py (check_shop's Maximum price type gains --clear, commit caf4b711) and nothing under abx/tests; no merge commits; no file under abx/ and not server.py differs from origin/main 72bf2f98. The changed line needs this round's verifier's ruling in DECISIONS.md", "result": "pass", "evidence": "tests-changed.txt"},
        {"name": "focus and frontmost checks of the integration run (11 lines)", "result": "not-exercised", "evidence": "screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-repro.txt, screen-state-forced.txt)"},
    ],
    "findings": [],
    "summary": "V1 reproduced on demand: with type's click forced onto the Maximum price field's spin-up arrow (spin_abx.py), `abx type <Maximum price> 150` exits 0, prints ok and leaves 1150 in 2 of 2 loads, and `type 150 --clear` leaves 150 in 2 of 2 after the same step (repro-spinner.txt). abx code is out of this issue's scope (INTENT.md) and #412 tracks its fix, so commit caf4b711 adds --clear to check_shop's price type, one changed test line recorded in DECISIONS.md for the verifier's ruling. With the forced click in both journey runs, the r1 head fails check 258 and the fix passes 258 to 261 (forced-shop.txt). REPORT.md now lists the defect under 'abx errors met on the way' with #412. The r1 verifier's finding cites integration.txt line 202 for max=1150; the line is 203.",
}
Path(__file__).with_name("verdict.json").write_text(json.dumps(v, indent=1) + "\n")
