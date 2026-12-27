"""r2 verifier #359: writes verdict.json."""
import json
from pathlib import Path

V = {
 "stage": "06-verify", "round": 2, "role": "verifier", "model": "claude-opus-5-5",
 "inputs_read": [
  "pstack poteto-mode worker.md, SKILL.md; principle leaves prove-it-works, explain-the-number",
  "dev-skills/devel-workflow/SKILL.md, references/roles.md, references/verdict.schema.json, scripts/gate.py",
  "gh issue view 359, 412, 149, 340 (comments mentioning #34)",
  "INTENT.md, REPORT.md (fix-wave diff in 183fcb43), r1-verifier/verdict.json, rf1-coder/verdict.json, forced_shop.py, spin_abx.py, forced-shop.txt, spinner-evidence.txt, integration.txt lines 202-205 and 233-244",
  "git show caf4b711 (t_abx.py check_shop line, DECISIONS.md #359 entry); git show 183fcb43 -- REPORT.md",
  "abx/abx/cli.py cmd_type (--clear after the click), abx/abx/human.py clear_key_events; stealth-check/www/shop/index.html change/Go handlers; stealth-check/t_abx.py check_wait_popup, run_checks order; stealth-check/www/waitpopup.html",
  "git merge-tree --write-tree HEAD origin/main (conflicts in t_abx.py ALL_CHECKS[258] and DECISIONS.md)",
 ],
 "checks": [
  {"name": "full unit suite at 183fcb43: 1011 passed, exit 0", "result": "pass", "evidence": "unit.txt"},
  {"name": "V1 fixed: coder's forced_shop.py (type's click forced onto the Maximum price spin-up arrow, probe dx 0.388 dy -0.238 in both runs) at 183fcb43 on ports 9353/8874: the page records change 1 at the click, then 150; counts 60,30,20,20,16,12,12,12 and url shop/product.html?id=37 in both runs; checks 258-261 PASS, exit 0. Negative control, same forced click on the r1 head 3a214612 (no --clear): change 1 then 1150, counts stay 16, check 258 FAIL, exit 1 (forced-shop-r1head.txt)",
   "result": "pass", "evidence": "forced-shop-head.txt"},
  {"name": "V1 Done-when bullet 'the evidence lists every abx error met on the way; each defect gets its own issue': REPORT.md section 'abx errors met on the way' lists the number-field defect with #412 (open, its body asks for its own t_abx.py check); the cited rf1-coder lines (integration.txt 202-205, 233-244; spinner-evidence.txt dx -0.084 in both runs) say what REPORT.md claims",
   "result": "pass", "evidence": "../REPORT.md"},
  {"name": "integration t_abx.py at 183fcb43, lane A2 (9350/8871), screen locked: shop checks 258-261 PASS in all 4 runs (counts [60],[30],[20],[20],[16],[12],[12],[12], url .../shop/product.html?id=37, errors []); B5, A11 and B3 (lines 237, 243, 244) list all 5 shop loads. Run 1 and repeat 3 exit 1 with one FAIL each, the #34 wait-tab check (no popup=1 request reached the server); repeats 1 and 2 give 259 PASS, 0 FAIL. Main fails the #34 check at the same rate in the same lane (finding R2-N1), so no check main passes is lost to this diff (raw runs: integration.txt, integration-rerun1..3.txt)",
   "result": "pass", "evidence": "fail-tally.txt"},
  {"name": "main-vs-branch regression: the same t_abx.py command on origin/main b9638e64 (git archive export, same lane): 256 PASS, 0 FAIL, 11 not exercised, exit 0. By check name against each branch run, the only differences are the branch's 4 new shop checks (PASS), main's #312 hiddendate check (not on the branch, which predates b9638e64), and in 2 of 4 branch runs the #34 wait-tab check (R2-N1). Same reproduction of #34 with the preceding page check (main 72bf2f98: wizard then wait-popup; branch: shop then wait-popup), alternating, 5 each: main fails 2 of 5, branch 1 of 5; alone it fails 0 of 5 on each (integration-main.txt, main-vs-reruns.txt, flake34-prev-ab.txt, flake34-ab.txt)",
   "result": "pass", "evidence": "main-vs-branch.txt"},
  {"name": "tests-changed since tests commit cab03eb7: one changed line of stealth-check/t_abx.py (caf4b711, --clear on check_shop's Maximum price type), nothing under abx/tests, no merge commits, no abx/ or server.py change against merge base 72bf2f98. Ruled accepted by this verifier in DECISIONS.md",
   "result": "pass", "evidence": "tests-changed.txt"},
  {"name": "focus and frontmost checks of every integration run (11 lines each)", "result": "not-exercised",
   "evidence": "screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-main.txt, screen-state-rerun1..3.txt)"},
 ],
 "findings": [
  {"id": "R2-N1", "severity": "nit", "lens": "regression",
   "location": "stealth-check/t_abx.py check_wait_popup (ALL_CHECKS[63]); stealth-check/www/waitpopup.html",
   "claim": "Main already has this (#149). The #34 wait-tab check failed in 2 of 4 full t_abx.py runs at 183fcb43, and 1 of the 3 repeats, so under the 0-of-3 rule it is a finding, not a flake. Every FAIL has the same shape: click 2.3 s, wait 5.3-5.4 s, new tab=False, and no popup=1 request in headers.jsonl, so the page's late window.open opened nothing. Main does no better: with the same preceding page check, main 72bf2f98 fails 2 of 5 and the branch 1 of 5; alone it passes 5 of 5 on each. The branch changes no abx code, waitpopup.html or check_wait_popup; check_shop runs just before it because every page check goes before this last one.",
   "evidence": "fail-tally.txt, integration-rerun3.txt line 205, flake34-prev-ab.txt, flake34-ab.txt, tests-changed.txt",
   "reproduced": True,
   "fix": "None in this PR. #149 tracks the check's timing dependence; this round's data is added there as a comment."},
 ],
 "summary": "",
}
V["summary"] = ("V1 is fixed. With type's click forced onto the Maximum price spin-up arrow, the branch head types 150 after the "
  "spin step (change 1, then 150) and passes checks 258-261; the r1 head under the same forced click reads 1150 and fails 258. "
  "REPORT.md lists the defect with #412. The one changed test line (--clear) is ruled accepted in DECISIONS.md. Unit suite 1011 "
  "passed. Shop checks pass in all 4 full runs at 183fcb43; the only FAIL is the #34 wait-tab check (2 of 4), which main fails "
  "at the same rate (R2-N1, nit, #149). For the gatekeeper: origin/main moved to b9638e64, and merging it conflicts in "
  "t_abx.py (main's #312 check also takes ALL_CHECKS[258], so the shop checks become 259-262) and in DECISIONS.md.")
Path(__file__).with_name("verdict.json").write_text(json.dumps(V, indent=1, ensure_ascii=False) + "\n")
