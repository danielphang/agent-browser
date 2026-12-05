Closes #6

# #6 Native `<select>`: `abx select`, gatekeeper report (burn-down loop 3)

**Outcome: merged under the merge rule.** The last verifier (`rvf1-verifier`) and the last reviewer (`r2-review`) both gate `pass`. Neither has an open `blocking` finding or a failed check. The r2 reviewer read the final code diff at c16f4f8; HEAD adds only evidence after that. The branch is already based on origin/main 6551031, and the full unit suite on it passes (333 passed, `rebased-tests.txt`). Gates for every verdict are in `gates.txt`.

## What changed
`abx select <eN> "<option>"` chooses an option of a native `<select>` using only trusted input, and never sets the value from script. The code is in `abx/abx/cli.py` `cmd_select` and `abx/abx/page.py`. It works in these steps:
1. Read the options in the isolated world.
2. Match the label exactly. If no label matches exactly, match ignoring case.
3. Click the select. On macOS this also opens the native menu.
4. Type the label's US-keyboard prefix key by key until type-ahead selects the option. If type-ahead cycles instead (`11`, `22`, `2` after `10`), wait 1.2-1.6 s for it to reset and press the first character again, once per option that starts with it.
5. Click again only if the AX tree says the menu is still `expanded`.

These are refused before any input:
- unknown, disabled, `hidden` and CSS-hidden options
- options in `<optgroup disabled>` or `<fieldset disabled>`
- labels with no US-keyboard start
- list boxes, non-selects and stale refs

The page can change while abx is typing. There are three outcomes:
- `the page replaced the dropdown while selecting`: a change handler re-rendered the select; abx stops before the next key.
- `the page changed while selecting (now <url>)`: an option passed on the way navigated.
- `not read back: …` (exit 0): the page navigated on keys that can select only the wanted option. abx never prints `selected:` without reading the value back.

No new CDP method was added: `Accessibility.getFullAXTree`, which is already allowlisted, reads `expanded`.

Other changes:
- Test page `stealth-check/www/select.html`.
- The probe now records `input`/`change` events and select values.
- `t_abx.py` has 3 new `select:` checks.
- Unit tests are in `abx/tests/test_select.py`.
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `TELLS.md` (C16/C17), `DECISIONS.md`.

## Proof (paths relative to `evidence/issues/6-native-select/`)
| check | result | evidence file |
|---|---|---|
| Red before the implementation (13 failed), then green | pass | r1-coder/red.txt |
| Full unit suite on the branch, up to date with origin/main 6551031 (macOS) | 333 passed | rebased-tests.txt |
| Integration t_abx.py at 6387f30: 74 PASS, including the 3 `select:` checks (France chosen by trusted Shift+F, trusted input+change, progFocus 0; multi-word type-ahead; unknown option refused with no change). The only FAILs are the 3 focus checks the lock forces to NOT EXERCISED. The code is byte-identical at HEAD | pass | rvf1-verifier/integration.txt, r2-review/code-since-rvf1.txt |
| Issue proof on select.html (throwaway Chrome): Country -> United States, exit 0, `selected:`, value us, trusted input+change, keydowns on the select | pass | r5-verifier/verify-branch.txt |
| Main vs branch: every t_abx.py check main passes also passes on the branch (main 71 PASS, branch 74 PASS) | pass | r5-verifier/regression-compare.txt |
| No new CDP method; no script value setting; the allowlist test passes | pass | r2-review/allowlist.txt |
| Tests diff since the tests commit 3648171: 2 removed/changed lines, both ruled accepted (verifier r4); the rf4 changed line was ruled accepted (verifier r5) | pass | r2-review/tests-diff.txt, r5-verifier/tests-diff.txt |
| Earlier defects fixed and re-checked: V1 cycling, V3 disabled optgroup, V4/V8/V12 jump menus, V6/V9 hidden options, V7 re-render, V10 fieldset disabled, R1 untypeable label | pass | r5-verifier/verify-branch.txt, rvf1-verifier/r1-repro-after.txt |

## Unproven / not exercised
- **The 3 integration focus/front-app checks**: not exercised on the final code. The screen was locked (`rvf1-verifier/screen-state.txt`: com.apple.loginwindow). The diff does not touch `chrome.py` launch or focus code, or the `restore_front` command flow.
- **The visible macOS NSMenu**: never seen. Still unproven: whether the menu appears over another app, whether type-ahead reaches the open menu, and whether the second click closes it. Tracked in #49 (needs-user).
- **Real-site acceptance**: none was run.

## Deferred (follow-up #139)
- **r4 verifier, should-fix level, found in a re-check round**: a jump menu where the wanted option shares its first letter with another option. Go -> United Kingdom is chosen, but abx reports `the page changed` and exits 1. Evidence: r4-verifier/verify-branch.txt.
- **RV2-1**: wrong `selected:` name in the error when selectedIndex is -1. Evidence: r2-review/repro.txt.
- **RV2-2**: stale test name.
- **RV2-4**: the DESIGN-abx.md entry lags the code.
- **RV2-5**: `cmd_select` readability.
- **RV2-3** (this REPORT.md was stale) is fixed by this report.
- Earlier deferrals: #50 (C16 tells: intermediate change events, compressed mousedown) and #49 (the visible-menu proof).

## Decisions made without you
- Click, then type-ahead, then click, chosen over keyboard-only focus (Tab). No new CDP method was added.
- Options that are `:disabled`, `hidden` or CSS-hidden are refused, treating hidden options as a honeypot risk.
- Fallback for type-ahead cycling: wait more than 1 s, then press the first character again.
- When the page navigates on keys that can select only the wanted option, abx reports `not read back:` (exit 0) and does not claim `selected:`.
- Test-change rulings by the verifiers in r4 and r5 (DECISIONS.md): accepted.
- Gatekeeper: merged with nits open, before the loop cap (no should-fix was open). The nits and the r4 follow-up defect are deferred to #139, recorded in DECISIONS.md.

---

# Per-round tables (generated by report.py)

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-6-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py with the new select: checks", "visible macOS menu (screen unlocked): menu over another app, focus, second click closes it"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| spike: click opens the menu (AX expanded), CDP Escape/ArrowDown/Enter don't close or move it, typed letter selects with trusted input+change, second click closes | pass | `r1-coder/spike.txt` |
| red run: new select tests fail before the implementation (13 failed, 115 passed) | pass | `r1-coder/red.txt` |
| unit suite green after implementation (128 passed) | pass | `r1-coder/pytest.txt` |
| tests unchanged since the tests commit | pass | `r1-coder/tests-diff.txt` |
| local proof: abx select picks France / United States / united kingdom / Uruguay / Large; probe trusted input+change, keydowns on the select, progFocus 0, untrustedInput false, cdpEver false; AX expanded False after each; unknown option, non-select, point target, stale ref refused | pass | `r1-coder/proof.txt` |
| integration t_abx.py with the new select: checks | not-exercised | integration-not-run.txt: coder is not lane A (only lane A runs integration); t_abx.py compiles |
| visible macOS menu (screen unlocked): menu over another app, focus, second click closes it | not-exercised | integration-not-run.txt: frontmost is com.apple.loginwindow (screen locked) |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-6-verify", "round": 1, "role": "verifier", "failed_checks": ["edge page: repeated-character option ('11', '22' in a 1..31 day select, '11' in a 1..12 month select) selected -> error: could not select '11' by typing (selected: '10'); '22' -> '20'; month '11' -> '10'", "edge page: single-character option '2' when the current selection is after it ('10') (case 'Day 2 2 s after a failed Day 11': error, selected '20')"], "not_exercised": ["integration focus checks (3) with the screen unlocked", "real macOS NSMenu visible (screen unlocked): typing reaches the open menu, second click closes it, no focus steal"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run: 128 passed | pass | `r1-verifier/pytest.txt` |
| tests untouched since tests commit 3850532 (abx/tests, stealth-check/t_abx.py): empty diff | pass | `r1-verifier/tests-diff.txt` |
| integration t_abx.py: 44 PASS incl. the 3 select: checks (trusted keys on the select, trusted input+change, value fr/us, unknown option refused with no change); 0 real FAIL | pass | `r1-verifier/integration.txt` |
| integration focus checks (3) with the screen unlocked | not-exercised | integration.txt: FAIL lines read 'NOT EXERCISED: screen locked (frontmost=loginwindow)' |
| issue proof on select.html (throwaway Chrome 9351): United States, Canada, UNITED KINGDOM, Medium, Medium-again chosen; probe: only trusted input/change, keydowns targeted at the select, untrustedInput False, cdpEver False, webdriver False, progFocus 0; Huge refused exit 1 listing options | pass | `r1-verifier/verify.txt` |
| edge page: day 31, prefix-label 'Can' before 'Canada', label attribute 'Bravo', optgroup 'Sri Lanka', 'Aaron'/'Aab' chosen; menu expanded False after every command | pass | `r1-verifier/verify.txt` |
| fresh-page single-option cases: day 2, 1, 12 and month 12 chosen; expanded False after | pass | `r1-verifier/verify2.txt` |
| edge page: repeated-character option ('11', '22' in a 1..31 day select, '11' in a 1..12 month select) selected -> error: could not select '11' by typing (selected: '10'); '22' -> '20'; month '11' -> '10' | fail | `r1-verifier/verify2.txt` |
| edge page: single-character option '2' when the current selection is after it ('10') (case 'Day 2 2 s after a failed Day 11': error, selected '20') | fail | `r1-verifier/verify2.txt` |
| real macOS NSMenu visible (screen unlocked): typing reaches the open menu, second click closes it, no focus steal | not-exercised | screen locked: verify.txt line 'frontmost: bundleID=com.apple.loginwindow' |

Findings:
- **V1** (should-fix) Typing the option's label is not enough under Chrome's type-ahead: (a) when the same character repeats ('11', '22', 'Aa…') Chrome cycles to the next option starting with that character instead of matching the prefix, and (b) a single character searches from the option after the current one. So day '11'/'22', month '11' (card expiry, birth date forms) and '2' when '10' is selected cannot be chosen. The command fails with exit 1, but only after leaving the select on a wrong option ('10'/'20') with trusted change events fired. SKILL.md says only options starting with a non-ASCII character are unreachable, which is wrong. — verify2.txt (cases Day 11, Day 22, Month 11, Day 2 after Day 11; probe change log 1 -> 10 -> 20)

### r2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-6-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py", "visible macOS menu (screen unlocked)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced before the fix: Day 11, Day 22, Month 11 and Day 2 after 10 exit 1 on 10/20 | pass | `r2-coder/repro-before.txt` |
| red: new ChromeTab (Blink type-ahead model) tests fail before the fix (4 failed) | pass | `r2-coder/red.txt` |
| unit suite green after the fix (140 passed); removing the 1.2-1.6 s pause fails test_select_waits_for_type_ahead_to_forget_before_cycling (checked by hand, not saved) | pass | `r2-coder/pytest.txt` |
| V1 fixed on a throwaway Chrome: verifier's verify2.sh all cases exit 0 with the option selected, AX expanded False; probe shows >1 s gap before the repeated key and trusted input+change | pass | `r2-coder/after.txt` |
| regression: verifier's verify.sh (select.html + edge.html) all selects succeed except the expected refusals (Huge, Zulu text); untrustedInput False, cdpEver False, progFocus 0 | pass | `r2-coder/regression.txt` |
| test change ruled wrong in DECISIONS.md (#6 r2): typed == 'Z' relaxed to set(typed) == {'Z'}; other test changes are additions | pass | `r2-coder/tests-diff.txt` |
| integration t_abx.py | not-exercised | integration-not-run.txt: coder is not lane A |
| visible macOS menu (screen unlocked) | not-exercised | integration-not-run.txt: frontmost is com.apple.loginwindow (screen locked) |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-6-verify", "round": 2, "role": "verifier", "failed_checks": ["option inside a <optgroup disabled> (Mars) is refused before any input", "jump menu (onchange navigates): clean error"], "not_exercised": ["integration focus/front-app checks (3)", "real macOS NSMenu visible (screen unlocked): typing reaches the open menu, second click closes it, no focus steal"], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run: 140 passed | pass | `r2-verifier/pytest.txt` |
| integration t_abx.py: 44 PASS incl. 3 select: checks (trusted keys on the select, trusted input+change, multi-word type-ahead, unknown option refused, no change) | pass | `r2-verifier/integration.txt` |
| integration focus/front-app checks (3) | not-exercised | integration.txt: FAIL lines say 'NOT EXERCISED: screen locked (frontmost=loginwindow)' |
| no new CDP method; no Runtime.enable/insertText/scrollIntoView/bringToFront/activateTarget/value setting in the abx diff | pass | `r2-verifier/allowlist.txt` |
| tests diff since tests commit 3850532: only abx/tests/test_select.py; additions plus one relaxed assertion (see V5) | pass | `r2-verifier/tests-diff.txt` |
| V1 re-proved independently on a throwaway Chrome (9352): Day 11 (1->10->11), Day 22 from 2, Day 2 from 29 (walks 20..29, 2), Day 3 from 22 and from 31; exit 0, value set, AX expanded False | pass | `r2-verifier/verify.txt` |
| new edge paths: space in prefix (New York/New Jersey), punctuation-heavy timezone labels sharing a 12-char prefix, $10/$100/$1000, A/AA/AAA Battery, 'Zug' after 'Zug 2', years 2030/2034/2031, Jun/Jul/Jan; all exit 0 with the option selected and the menu closed | pass | `r2-verifier/verify.txt` |
| stealth on the edge page: every input/change trusted, keydowns all targeted at the select, untrustedInput False, cdpEver False, webdriver False, progFocus 0 | pass | `r2-verifier/verify.txt` |
| option inside a <optgroup disabled> (Mars) is refused before any input | fail | `r2-verifier/snapshot-options.txt` |
| jump menu (onchange navigates): clean error | fail | `r2-verifier/verify.txt` |
| real macOS NSMenu visible (screen unlocked): typing reaches the open menu, second click closes it, no focus steal | not-exercised | screen locked: verify.txt 'frontmost: bundleID=com.apple.loginwindow' |

Findings:
- **V3** (should-fix) An option inside <optgroup disabled> has option.disabled === false, so pick_option accepts it (the snapshot lists it as a plain option), type-ahead can never reach it, the fallback walks other options and the command exits 1 having left the select on a different option ('Mercury') with a trusted change fired. A disabled option is refused before any input; this one should be too. — snapshot-options.txt ('option "Mars"' listed; 'error: could not select 'Mars' by typing (selected: 'Mercury')'; changes [('input','Mercury',True),('change','Mercury',True)])
- **V4** (should-fix) On a jump menu (onchange navigates), the first pass-through option ('United Kingdom' on the way to 'United States') navigates the page and abx exits 1 with a raw 'error: CDPError: DOM.resolveNode: Node with given id does not belong to the document'. The navigation itself is the documented C16(b)/SKILL.md consequence, but the agent gets an internal CDP error rather than being told the page navigated (to ?v=gb). — verify.txt (jump menu: '[exit 1]', CDPError line; snapshot after: 'jump.html?tag=jumped&v=gb'; probe changes [('input','gb'),('change','gb')])

### r3-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-6-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (3 FAIL lines marked NOT EXERCISED)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V3, V4, V6 reproduced before the fix on a throwaway Chrome (9353): Mars -> exit 1 'could not select' with planet left on Mercury (trusted change); Cherry (hidden) selected; jump menu -> raw 'CDPError: DOM.resolveNode ...' with the page on ?v=gb | pass | `r3-coder/repro-before.txt` |
| red: the two new r3 unit tests fail against the r2 production code | pass | `r3-coder/red.txt` |
| unit suite green after the fix (142 passed) | pass | `r3-coder/pytest.txt` |
| after the fix: Mars and Cherry refused before any input ('option ... is disabled or hidden', no planet change before Venus in the probe); Venus and Coconut still selected with trusted input+change, untrustedInput False, cdpEver False; jump menu -> 'error: the page changed while selecting (now http://127.0.0.1:8799/jump.html?tag=jumped&v=gb); run snapshot' | pass | `r3-coder/repro-after.txt` |
| integration t_abx.py: 44 PASS incl. the 3 select checks; same result as r2-verifier | pass | `r3-coder/integration.txt` |
| integration focus checks (3 FAIL lines marked NOT EXERCISED) | not-exercised | integration.txt: screen locked (frontmost=com.apple.loginwindow) |
| test changes since the tests commit 3850532: additions, plus the r2 relaxation of typed == 'Z' now bounded (len <= 3, V5); orchestrator to rule on it (DECISIONS.md #6 entry) | pass | `r3-coder/tests-diff.txt` |

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "issue-6-verify", "round": 3, "role": "verifier", "failed_checks": ["new path: change handler replaces the <select> in place (same URL, React/HTMX-style re-render) -> clean 'page changed' error and no stray keys", "new path: jump menu whose wanted option itself navigates (Go -> Canada, reached by the first key) -> reported as success"], "not_exercised": ["integration focus/front-app checks (3)", "real macOS NSMenu visible (screen unlocked): typing reaches the open menu, second click closes it, no focus steal"], "blocking": 0, "should_fix": 2, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run at dfcc8db: 142 passed | pass | `r3-verifier/pytest.txt` |
| integration t_abx.py: 44 PASS incl. 3 select: checks (trusted keys on the select, trusted input+change, progFocus 0, multi-word type-ahead, unknown option refused with no change) | pass | `r3-verifier/integration.txt` |
| integration focus/front-app checks (3) | not-exercised | integration.txt: screen locked, FAIL lines say 'NOT EXERCISED: screen locked (frontmost=loginwindow)' |
| tests diff since tests commit 3850532: only test_select.py; 90 additions, 2 removed lines (sleep monkeypatch made model-aware; typed=='Z' relaxed to set=={'Z'} and len<=3, pending orchestrator ruling in DECISIONS.md); no test removed or skipped | pass | `r3-verifier/tests-diff.txt` |
| no new CDP method (only Accessibility.getFullAXTree, already used by snapshot); no Runtime.enable/insertText/scrollIntoView/bringToFront/activateTarget/value or selectedIndex setting/dispatchEvent in added abx lines; allowlist test passes | pass | `r3-verifier/allowlist.txt` |
| V3 re-proved independently (throwaway Chrome 9354): Mars in <optgroup disabled> refused before any input, exit 1, no planet change before Venus | pass | `r3-verifier/verify.txt` |
| V6 re-proved: Cherry (hidden attribute) refused before any input, exit 1 | pass | `r3-verifier/verify.txt` |
| V4 re-proved: jump menu Go -> United States passes United Kingdom which navigates; error 'the page changed while selecting (now ...v=gb); run snapshot', no raw CDPError | pass | `r3-verifier/verify.txt` |
| regression on edge2: Venus, Coconut, Day 11 (1->10->11), Zug (after Zug 2) all exit 0; every input/change trusted, keydowns on the select, untrustedInput False, cdpEver False, webdriver False, progFocus 0 | pass | `r3-verifier/verify.txt` |
| new path: selected placeholder <option disabled selected hidden> -> choose Medium works (exit 0, trusted change); the placeholder itself is refused | pass | `r3-verifier/verify.txt` |
| new path: option in an enabled <optgroup> (Spain) selected; selecting the already-selected option (case-insensitive 'spain') sends no key and no change | pass | `r3-verifier/verify.txt` |
| new path: change handler replaces the <select> in place (same URL, React/HTMX-style re-render) -> clean 'page changed' error and no stray keys | fail | `r3-verifier/jump-repeat.txt` |
| new path: jump menu whose wanted option itself navigates (Go -> Canada, reached by the first key) -> reported as success | fail | `r3-verifier/jump-repeat.txt` |
| real macOS NSMenu visible (screen unlocked): typing reaches the open menu, second click closes it, no focus steal | not-exercised | screen locked: verify.txt 'frontmost: bundleID=com.apple.loginwindow' |

Findings:
- **V7** (should-fix) The r3 fix assumes a select replaced by a change handler raises CDPError; it does not. DOM.resolveNode still resolves the detached old node, so SELECTED_JS keeps reading its stale selectedIndex, type_text keeps going and every remaining key lands on <body> (n,i,t,e,d,' ',S,t,a,t,e,s then the fallback U,U: 14 stray trusted keystrokes into the page, which can fire site keyboard shortcuts), and abx exits 1 with the misleading "could not select 'United States' by typing (selected: 'United Kingdom')". Reproduced 3/3 (verify.txt run + 2 in jump-repeat.txt). The code comment and DECISIONS.md r3 entry claim this path ('or replaced the select') is handled. — jump-repeat.txt (rr1/rr2: keydowns [('U','rer'), ('n','body'), ... ('U','body')]; error: could not select ...); verify.txt (Rerender case); edge3.html (#rer)
- **V8** (should-fix) On a jump menu where the WANTED option navigates (Go -> Canada: the first key selects it, its onchange navigates), the option was chosen and the site did what it should (probe go='ca', trusted input+change, page now ?v=ca), yet abx exits 1 'the page changed while selecting'. Deterministic 4/4. The agent is told it failed when it succeeded; jump menus (language/region/page pickers) usually navigate on the chosen option, so this is the common case, not the pass-through one V4 covered. — jump-repeat.txt (runs 1-3: error ... v=ca, exit 1); verify.txt (jump2 probe: go 'ca', input+change trusted; select Canada exit 1)

### c2-coder — coder (fresh, burn-down loop 3 carry-over: c2-coder) round 4

gate: `{"gate": "pass", "stage": "issue-6-code", "round": 4, "role": "coder (fresh, burn-down loop 3 carry-over: c2-coder)", "failed_checks": [], "not_exercised": ["integration focus/front-app checks (3)", "visible macOS NSMenu (#49): menu over another app, type-ahead into the open menu, second click closes it"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| rebase onto origin/main (6551031): conflicts in t_abx.py, probe.js, README.md, TELLS.md, DECISIONS.md, DESIGN-abx.md, cli.py resolved keeping both; select tells renumbered C15/C16 -> C16/C17 (main's C15 = non-ASCII typing); select: checks moved to ALL_CHECKS[72..74] | pass | `c2-coder/integration.txt` |
| red: 4 of the 5 new loop-3 unit tests fail before the fix (the 5th, the V8 guard, passes before and after on purpose) | pass | `c2-coder/red.txt` |
| unit suite on the rebased branch with the fix: 330 passed | pass | `c2-coder/pytest.txt` |
| integration t_abx.py on the rebased branch: 74 PASS incl. the 3 select: checks and every check main has (main-vs-branch regression); only FAILs are the 3 focus checks marked NOT EXERCISED: screen locked | pass | `c2-coder/integration.txt` |
| integration focus/front-app checks (3) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) at every check; integration.txt FAIL lines say NOT EXERCISED |
| visible macOS NSMenu (#49): menu over another app, type-ahead into the open menu, second click closes it | not-exercised | screen-state.txt: screen locked (com.apple.loginwindow) during this loop, although the brief expected it unlocked |
| tests diff since the rebased tests commit 3648171: 127 added lines, 2 removed (the r2 lines already listed: no_sleep monkeypatch made model-aware, typed == 'Z' relaxed = V5, still awaiting the verifier's ruling); no test removed or skipped | pass | `c2-coder/tests-diff.txt` |
| no new CDP method in added abx lines (only Accessibility.getFullAXTree, allowlisted); allowlist tests pass | pass | `c2-coder/allowlist.txt` |
| issue proof re-run on the verifier r3 pages (throwaway Chrome 9356): V8 Go -> Canada 3/3 exit 0 'selected: "Canada"', url=...v=ca, trusted input+change; V4 Go -> United States still 'the page changed while selecting (now ...v=gb)'; V7 Rerender -> United States 2/2 'the page replaced the dropdown while selecting', keydowns only Shift+U on the select (no stray keys to body); Rerender -> Canada (wanted option re-renders) exit 0; V9 Cobalt (display:none) refused; V10 fieldset-disabled -> 'cannot select (disabled)'; Shirt -> Medium and Color -> Cyan still selected, progFocus 0 | pass | `c2-coder/repro.txt` |

### r4-verifier — verifier round 4

gate: `{"gate": "fail", "stage": "issue-6-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/front-app checks (3)", "real macOS NSMenu visible (screen unlocked)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 42508cc: 330 passed | pass | `r4-verifier/pytest.txt` |
| integration t_abx.py on the branch: 74 PASS incl. the 3 select: checks; the only FAILs are the 3 focus checks marked NOT EXERCISED: screen locked | pass | `r4-verifier/integration.txt` |
| integration focus/front-app checks (3) | not-exercised | screen-state-integration.txt: frontmost com.apple.loginwindow (screen locked); integration.txt FAIL lines say NOT EXERCISED |
| main-vs-branch regression: t_abx.py on an archive of origin/main 6551031 gives 71 PASS; every check main passes also passes on the branch (none missing); the branch adds the 3 select: checks (compares integration-main.txt with integration.txt) | pass | `r4-verifier/regression-compare.txt` |
| main-vs-branch, same select reproduction: main has no select command (argparse exit 2 on every case); branch results in verify-branch.txt (branch side: verify-branch.txt) | pass | `r4-verifier/verify-main.txt` |
| tests diff since tests commit 3648171: 2 removed/changed lines (no_sleep patch made model-aware; V5 typed=='Z' relaxed), ruled accepted by this verifier in DECISIONS.md; the loop-3 tests commit 55daadf only adds lines and 42508cc touches no test (ruling: DECISIONS.md 'Verifier r4 ruling') | pass | `r4-verifier/tests-diff.txt` |
| no new CDP method or script value setting in the fix wave's abx lines; allowlist + select unit tests pass | pass | `r4-verifier/allowlist.txt` |
| issue proof (select.html, throwaway Chrome 9357): Country -> United States exit 0 'selected: "United States"', value us, trusted input+change, keydowns on the select, progFocus 0, snapshot afterwards shows the combobox = United States (not expanded) [verify-branch.txt (=== issue proof)] | pass | `r4-verifier/verify-branch.txt` |
| V8 re-check: jump menu Go -> Canada 3/3 exit 0 'selected: "Canada"', url=...v=ca, trusted input+change on the select [verify-branch.txt (=== V8 run 1-3)] | pass | `r4-verifier/verify-branch.txt` |
| V4 guard still holds: Go -> United States (United Kingdom passed on the way navigates) -> 'the page changed while selecting (now ...v=gb)', exit 1 [verify-branch.txt (=== V4 guard)] | pass | `r4-verifier/verify-branch.txt` |
| V7 re-check: Rerender -> United States 2/2 'the page replaced the dropdown while selecting', keydowns only Shift+U on the select (no stray keys to body); Rerender -> Canada (wanted option re-renders) exit 0; async 300 ms re-render (new edge4 #later) also stopped with no key on body [verify-branch.txt (=== V7 run 1-2, V7 reached, Later -> United States)] | pass | `r4-verifier/verify-branch.txt` |
| V9/V10 re-check: Cobalt (display:none) refused before input; Lock (fieldset disabled) -> 'cannot select (disabled)'; Shirt -> Medium, Color -> Cyan, Grouped -> Spain still selected with trusted changes [verify-branch.txt (=== V9, V10, regression)] | pass | `r4-verifier/verify-branch.txt` |
| real macOS NSMenu visible (screen unlocked) | not-exercised | screen-state.txt: com.apple.loginwindow (screen locked) at every run |

Findings:
- **V12** (blocking) Severity (b): abx reports success for something that did not happen. The V8 fix treats ANY failed read after the first key as 'the wanted option's change handler navigated' when type_ahead_target says the keys can select only that option; it never sees a change. On a select whose keydown handler swallows the key (preventDefault) and navigates, nothing is selected (value '' 50 ms after the C keydown, no input/change event) yet abx prints 'selected: "Canada"' and exits 0. The page is contrived (the coder declared this assumption, C2-1, in DECISIONS.md), but the same path claims success for any navigation that lands between the first key and the read (timer redirect, keyboard-shortcut handler that prevents the default). A DECISIONS.md assumption does not change the severity rule. — verify-branch.txt (=== new (C2-1 assumption): Hot -> Canada: 'selected: "Canada"' [exit 0]; probe hot: keydowns Shift, C on the select, changes []; landed: hotwas 'value=""'); edge4.html (#hot)

### rf4-coder — coder round 4

gate: `{"gate": "pass", "stage": "issue-6-fix-wave", "round": 4, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/front-app checks (3)", "tests diff since a3d2261: one added test plus one changed assert line in test_select_jump_menu_whose_wanted_option_navigates_reports_selected ('selected: \"Canada\"' -> the 'not read back:' line); proposed in DECISIONS.md, ruling is the r5 verifier's, not the coder's"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite after the fix: 331 passed | pass | `rf4-coder/pytest.txt` |
| integration t_abx.py: 74 PASS incl. the 3 select: checks; the only FAILs are the 3 focus checks marked NOT EXERCISED: screen locked | pass | `rf4-coder/integration.txt` |
| integration focus/front-app checks (3) | not-exercised | screen-state-integration.txt: frontmost com.apple.loginwindow (screen locked); integration.txt FAIL lines say NOT EXERCISED |
| issue proof (select.html, throwaway Chrome 9361): Country -> United States exit 0 'selected: "United States"', value us, trusted input+change (repro-after.txt, === issue proof) | pass | `rf4-coder/repro-after.txt` |
| tests diff since a3d2261: one added test plus one changed assert line in test_select_jump_menu_whose_wanted_option_navigates_reports_selected ('selected: "Canada"' -> the 'not read back:' line); proposed in DECISIONS.md, ruling is the r5 verifier's, not the coder's | not-exercised | tests-diff.txt; ruling pending (coder may not rule on its own test change) |
| no new CDP method: only the reported line changes; allowlist test passes | pass | `rf4-coder/allowlist.txt` |

### r5-verifier — verifier round 5

gate: `{"gate": "pass", "stage": "issue-6-verify", "round": 5, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/front-app checks (3)", "real macOS NSMenu visible (screen unlocked)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at a3c3d37 (branch based on current origin/main 6551031): 331 passed | pass | `r5-verifier/pytest.txt` |
| integration t_abx.py on the branch: 74 PASS incl. the 3 select: checks; the only FAILs are the 3 focus checks marked NOT EXERCISED: screen locked | pass | `r5-verifier/integration.txt` |
| integration focus/front-app checks (3) | not-exercised | screen-state-integration.txt: frontmost com.apple.loginwindow (screen locked); integration.txt FAIL lines say NOT EXERCISED |
| main-vs-branch regression: t_abx.py on an archive of origin/main 6551031 gives 71 PASS with the same 3 lock-forced FAILs; every check main passes also passes on the branch; the branch adds the 3 select: checks | pass | `r5-verifier/regression-compare.txt` |
| main-vs-branch, same select reproduction (16 cases): main has no select command (argparse exit 2 on every case, verify-main.txt); branch results in verify-branch.txt | pass | `r5-verifier/verify-main.txt` |
| tests diff: the fix wave adds one test and changes one assert line (V8 test, line added in 55daadf); ruled accepted by this verifier in DECISIONS.md 'Verifier r5 ruling'; since tests commit 3648171 the only other removed lines are the 2 ruled in r4 | pass | `r5-verifier/tests-diff.txt` |
| the changed V8 test and the new V12 test are red on the pre-fix cli.py (a3d2261) with a3c3d37 tests: 2 failed | pass | `r5-verifier/red-check.txt` |
| no new CDP method or script value setting in the fix wave's abx lines; allowlist test passes | pass | `r5-verifier/allowlist.txt` |
| issue proof (select.html, throwaway Chrome 9363): Country -> United States exit 0 'selected: "United States"', value us, keydowns on the select, trusted input+change, progFocus 0 [verify-branch.txt (=== issue proof)] | pass | `r5-verifier/verify-branch.txt` |
| V12 re-check: Hot -> Canada (keydown swallowed, page navigates, nothing selected) now prints 'not read back: the page changed after typing "C", which can select only "Canada" here; snapshot to check' exit 0, no 'selected:' line; probe changes [] [verify-branch.txt (=== new (C2-1 assumption))] | pass | `r5-verifier/verify-branch.txt` |
| V8 path after the fix: jump menu Go -> Canada 3/3 exit 0 with the 'not read back:' line and url=...v=ca; trusted input+change on the select; V4 guard (Go -> United States) still errors exit 1 [verify-branch.txt (=== V8 run 1-3, V4 guard)] | pass | `r5-verifier/verify-branch.txt` |
| earlier fixes unchanged: V7 re-render (sync 2/2 and async 300 ms) stops with 'the page replaced the dropdown', V9 Cobalt refused, V10 Lock disabled, Shirt/Color/Grouped still selected [verify-branch.txt] | pass | `r5-verifier/verify-branch.txt` |
| real macOS NSMenu visible (screen unlocked) | not-exercised | screen-state.txt: com.apple.loginwindow (screen locked) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-6-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run / main-vs-branch regression re-run by this reviewer"], "blocking": 0, "should_fix": 1, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD cd2e55f (merge-base == origin/main 6551031, no rebase needed): 331 passed | pass | `r1-review/pytest.txt` |
| tests-untouched: since tests commit 3648171 the only removed test lines are the two ruled in DECISIONS.md (r4 ruling); the rf4 changed line is ruled in 'Verifier r5 ruling' | pass | `r1-review/tests-diff.txt` |
| no CDP method off the allowlist: the only CDP method string added in abx/abx is Accessibility.getFullAXTree (already used by snapshot); allowlist test passes | pass | `r1-review/allowlist.txt` |
| issue proof (probe shows trusted keys + change, option chosen): read r5-verifier/integration.txt line 56, ALL_CHECKS[72] PASS with trusted input+change on #country, keys on the select, progFocus 0 | pass | `r1-review/../r5-verifier/integration.txt` |
| integration run / main-vs-branch regression re-run by this reviewer | not-exercised | reviewer role reads the diff; relies on r5-verifier integration.txt (74 PASS) and regression-compare.txt at a3c3d37; HEAD cd2e55f differs only by evidence/DECISIONS.md |

Findings:
- **R1** (should-fix) An option whose label has no leading US-keyboard text (non-ASCII first character such as 'Åland', or an empty placeholder label '') can never be typed, but abx only finds out after clicking: it clicks the select (on macOS opening the native menu), types nothing, clicks again to close it, then fails. Two trusted clicks and an open/close of the menu on a real page for a command that was bound to fail; every other unreachable case (unknown, disabled, hidden, list box) is refused before any input. — repro.txt (repro_test.py): 'could not select 'Åland' by typing (selected: 'Choose') | clicks: 2 | keydowns: 0'; same for label '' (clicks: 2)

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-6-review-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red first: new test_select_untypeable_label_fails_before_any_input (Åland, empty label) fails before the fix with 2 clicks | pass | `rvf1-coder/red.txt` |
| unit suite after the fix: 333 passed | pass | `rvf1-coder/pytest.txt` |
| reviewer's R1 reproduction now passes: 'cannot select ... by typing' with 0 clicks, 0 keydowns | pass | `rvf1-coder/repro-after.txt` |
| tests diff since f65872a: only added lines (one parametrized test), no ruling needed | pass | `rvf1-coder/tests-diff.txt` |
| no new CDP method; allowlist test passes | pass | `rvf1-coder/allowlist.txt` |
| integration t_abx.py | not-exercised | not run by this coder: the fix only raises Fail before any CDP input (code-diff.txt) and the integration lane (fixed ports, one at a time) was not assigned to this agent; the r-verifier regression run covers it |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-6-review-fix-wave-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: reviewer's repro_test.py now passes ('Åland' and '' refused with 0 clicks, 0 keydowns) | pass | `rvf1-verifier/r1-repro-after.txt` |
| R1 edges: whitespace-only label refused with no input; already-selected 'Åland' still succeeds with no input; 'Zürich' (ASCII prefix) still types and selects | pass | `rvf1-verifier/edge.txt` |
| unit suite at 6387f30: 333 passed | pass | `rvf1-verifier/pytest.txt` |
| tests-untouched: diff since f65872a on abx/tests and t_abx.py has 0 removed/changed lines (one added parametrized test) | pass | `rvf1-verifier/tests-diff.txt` |
| integration regression t_abx.py: 74 PASS; the only 3 FAILs are lock-forced NOT EXERCISED; all 3 select: checks PASS | pass | `rvf1-verifier/integration.txt` |
| focus/frontmost checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen locked (com.apple.loginwindow) per screen-state.txt; integration.txt lines 'NOT EXERCISED: screen locked' |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-6-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus/frontmost integration checks and the visible macOS NSMenu"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD c16f4f8 (merge-base == origin/main 6551031, no rebase needed): 333 passed | pass | `r2-review/pytest.txt` |
| tests-untouched: since tests commit 3648171 the only removed test lines are the two ruled 'accepted' in DECISIONS.md (verifier r4 ruling); the rf4 changed line is ruled in 'Verifier r5 ruling' | pass | `r2-review/tests-diff.txt` |
| no CDP method off the allowlist: the only CDP method string added in abx/abx is Accessibility.getFullAXTree (already allowlisted, used by snapshot); allowlist test passes | pass | `r2-review/allowlist.txt` |
| issue proof (local select.html, throwaway Chrome): rvf1-verifier integration.txt line 56 'PASS select: option chosen by trusted keys, trusted input+change' (value fr, trusted input+change on #country, keys on the select, progFocus 0); r5-verifier verify-branch.txt lines 138-147 (United States, exit 0, trusted changes). Code identical since rvf1 run | pass | `r2-review/../rvf1-verifier/integration.txt` |
| integration run on the final code (74 PASS, only 3 lock-forced FAILs): taken from rvf1-verifier at 6387f30; abx/stealth-check/skills/docs are byte-identical between 6387f30 and HEAD | pass | `r2-review/code-since-rvf1.txt` |
| main-vs-branch regression run (r5-verifier: main 71 PASS, branch 74 PASS, no check main passes fails on the branch) | pass | `r2-review/../r5-verifier/regression-compare.txt` |
| focus/frontmost integration checks and the visible macOS NSMenu | not-exercised | screen locked (com.apple.loginwindow) in ../rvf1-verifier/screen-state.txt; this reviewer ran no integration (reviewer reads the diff; one integration lane at a time) |

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
