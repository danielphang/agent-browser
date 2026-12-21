# #355 A ref from before an in-place redraw refuses, or presses the item it named

The round 1 coder wrote this report at `dab75310` (tests commit `4cb0acf3`, base `17418195`, which is `origin/main`).

## What changed

An old ref no longer presses a node that the page redrew to show another item.

- `abx snapshot` keeps the name it printed for each ref in the agent state (`snapshot.names`: every line with a
  name, those `--find` and `--max` leave out included).
- Before a ref act's pacing wait and again after it, `check_ref` runs `MISSING_WORDS_JS` on the ref's node in the abx
  isolated world. When the node no longer shows every word of that name, the act exits 1 with
  `error: stale ref, run snapshot (<ref> no longer shows "<name>")`, before any input. The node shows the words of
  its text, its name attributes, its labels and aria-labelledby elements, the quoted strings of its CSS content and
  its open shadow roots. A node that shows no word at all is not judged. On a mismatch, `DOM.describeNode` (pierce)
  looks for a closed shadow root under the node, and with one there the ref is not refused.
- `stealth-check/www/rerender.html` lists Product 1 to 10 under a Waterproof filter. After a 500 ms fake fetch the
  filter replaces every row node (`?mode=replace`) or rewrites the row nodes in place (`?mode=reuse`), so the old ref
  of Product 3 names the node that shows Product 6.
- `stealth-check/t_abx.py` gets `check_redraw`, checks 287 to 290: both modes, a new snapshot as the way on, and the
  calendar case found during the popup calendar work (#358): on `calendar.html`, the ref of
  January 18th after Next month.
- `skills/browser/SKILL.md` says to snapshot again after a redraw, shows the new error, and says what to do about a
  control whose text changes by itself. `DESIGN-abx.md`, `TELLS.md` (B13), `DECISIONS.md` and the
  `format_snapshot` row of `abx/tests/CONTRACT.md` follow.

## Proof

- **Red.** At the tests commit, with main's abx, 9 new unit tests fail: abx pressed the rewritten row
  (`r1-coder/red.txt`). Of the new integration checks, the reuse mode presses Product 6 and prints `ok`, and the
  calendar picks 2027-02-22, 3 of 3 loads each; the replace mode already refuses on main
  (`r1-coder/red-integration.txt`).
- **The issue's proof.** `mode=replace`: exit 1 `stale ref`, no mousedown, no link click logged, 3 of 3 fresh
  loads. `mode=reuse`: exit 1 `stale ref, run snapshot (eN no longer shows "Product 3")`, no mousedown, no link
  click logged, 3 of 3. A new snapshot then clicks Product 6 in all 6 loads. The calendar's old ref is refused 3 of 3
  (`r1-coder/integration.txt` lines 210 to 213, and `r1-coder/redraw-branch.txt`).
- **No false refusal.** On a scratch page of 27 controls whose names come from aria-label, alt, `<label>`,
  aria-labelledby, CSS content, hidden and aria-hidden text, uppercase text, inline-block and block parts, open and
  closed shadow roots, title, a soft hyphen, value and placeholder, the branch clicks every control main clicks
  except the countdown button `Ends in 8s`, which it refuses (`r1-coder/names-branch.txt`,
  `r1-coder/names-main.txt`). Both fail `Step 2: Pay` with the same `COVER_JS` TypeError, an open bug on main
  (#124). The first version also refused "Submit", "Track order" and "Order status"
  (`r1-coder/names-branch-before-pool-fixes-transcript.txt`).
- **Full integration run** with the fix, lane A, screen locked: 287 PASS, 0 FAIL, 23 not exercised (all forced by the
  lock), exit 0. The probe-wide checks read the 6 rerender.html loads (`r1-coder/integration.txt`).
- **Unit suite** with the fix: 1086 passed (`r1-coder/unit.txt`).
- **Tests untouched.** After the tests commit, `abx/tests/test_snapshot.py` gains two lines and the
  `format_snapshot` row of `abx/tests/CONTRACT.md` changes; `t_abx.py` and the other test files are unchanged
  (`r1-coder/tests-untouched.txt`). DECISIONS.md asks this round's verifier to rule on the CONTRACT.md row.

## Unproven or not exercised

- Focus checks: the screen was locked for every run (`r1-coder/screen-state*.txt`).
- No real site was used. Frame refs rewritten in place are proven by unit tests only.
- A control whose name changes by itself is refused once it has changed; main presses it. Extra words never refuse,
  so a row rewritten from "Product 3" to "Product 3 Pro" is still pressed, as on main.

## Decisions made without you

The #355 entry in `DECISIONS.md` records them: the word match and what it reads, the countdown tradeoff and the
alternative considered, the closed shadow root rule, the two test lines added after the tests commit, and the
CONTRACT.md row for the verifier to rule on.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red at the tests commit 4cb0acf3 with main's abx: 9 new unit tests fail because abx pressed the rewritten row (1077 passed) | pass | `r1-coder/red.txt` |
| red at the tests commit, new integration checks only: reuse mode (288) presses Product 6 and prints ok, calendar (290) picks 2027-02-22, 3 of 3 loads each; replace mode (287) and the way on (289) already pass on main | pass | `r1-coder/red-integration.txt` |
| full unit suite with the fix (content of dab75310): 1086 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A (CDP 9335, web 8771) with the fix, screen locked: 287 PASS, 0 FAIL, 23 not exercised (all lock-forced), exit 0; the probe-wide checks read the 6 rerender.html loads | pass | `r1-coder/integration.txt` |
| issue proof, mode=replace (check 287, integration.txt line 210): snapshot, click Waterproof, wait for 5 results, click the old ref of Product 3: exit 1 `stale ref, run snapshot`, no mousedown, the page logs no link click, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, mode=reuse (check 288, line 211): the same steps exit 1 `stale ref, run snapshot (eN no longer shows "Product 3")`, no mousedown, no link click logged, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| the way on (check 289, line 212): in those 6 loads a new snapshot's ref of Product 6 clicks Product 6, every command exits 0 | pass | `r1-coder/integration.txt` |
| the calendar's old ref, found during the calendar work (#358) (check 290, line 213): on calendar.html the ref of `Choose Monday, January 18th, 2027` from before Next month is refused, the page takes no date, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| redraw checks alone on the branch: checks 287 to 290 pass | pass | `r1-coder/redraw-branch.txt` |
| main-vs-branch regression run on a scratch page of 27 controls named from aria-label, alt, labels, aria-labelledby, CSS content, hidden and aria-hidden text, uppercase, inline-block and block parts, open and closed shadow roots, title, soft hyphen, value and placeholder: the branch clicks every control main clicks except the countdown `Ends in 8s` (decision, finding C355-2); both fail `Step 2: Pay` with the COVER_JS TypeError main already has (#124) | pass | `r1-coder/names-branch.txt` |
| tests-untouched: after the tests commit, test_snapshot.py gains 2 lines and loses none, t_abx.py and every other test file are unchanged, no merge commits; the CONTRACT.md format_snapshot row changes (finding C355-1) | pass | `r1-coder/tests-untouched.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (com.apple.loginwindow) for every run: screen-state.txt, screen-state-red.txt, screen-state-names.txt, screen-state-redraw.txt |
