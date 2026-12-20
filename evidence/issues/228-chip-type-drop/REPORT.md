# #228 `type` refuses when its click puts the caret in a mention chip

## What changed

`abx type` exits 1 with `nothing typed (focus is on a part of the field that takes no text)` when its click puts the
caret inside a `contenteditable=false` part of an editor, such as a mention chip, and it sends no key. Main sent the
keys there, none inserted text, and it printed `ok`. The code change is in `FOCUS_JS` (`abx/abx/page.py`), the page
question `type` already asks after its click. For a focused editor (contenteditable), `FOCUS_JS` now reads the caret
from the editor's own root, the document or an open shadow root. `skills/browser/SKILL.md` and `DESIGN-abx.md`
describe the new error, and `DECISIONS.md` records the two choices made without the user. No CDP method is added,
and `type` sends no new input.

## Cause

`r1-coder/repro/repro.py` runs `abx type <Chip> " yo"` ten times on the issue's Chip field (`Hi there ` and an `@Bob`
chip). The page logs where the selection sits at each mouse, key and input event. On main, 3 of 10 runs printed `ok`
with the field unchanged. In each of the 3, the press landed on the chip and Chrome put the caret inside the chip's
text (`#text("@Bob")@2 in span[ne]`). `Meta+ArrowDown` left the caret there, and the keys reached the editor with no
`input` event. In the other 7 runs the caret sat in `Hi there ` after the press, and ` yo` landed at the end
(`r1-coder/main-vs-branch.txt`).

For an editor inside an open shadow root, `document.getSelection()` reports `body@9`, the host's position. Only the
shadow root's `getSelection()` shows the caret (`r1-coder/repro/spike-main.jsonl`). A check on the document's
selection would refuse every editor in a shadow root, so `FOCUS_JS` asks the editor's root node.

## Proof

| run | main af9ed17a | branch |
|---|---|---|
| Chip field, 10 runs each (`r1-coder/main-vs-branch.txt`) | 7 appended, 3 `ok` with the field unchanged | 6 appended, 4 refused with no key, 0 `ok` unchanged |
| check 266: Reply and Shadow reply, chip across the click band, 3 loads | `ok`, keys sent, text unchanged (`r1-coder/red.txt`) | exit 1 with the new error, no key, text unchanged (`r1-coder/integration.txt`) |
| check 267: Note and Shadow note, chip first, 3 loads | ` tomorrow` appended (`r1-coder/red.txt`) | ` tomorrow` appended (`r1-coder/integration.txt`) |
| check 268: Chip field, 6 loads | 3 of 6 `ok` with the field unchanged (`r1-coder/red.txt`) | 2 appended, 4 refused with no key (`r1-coder/integration.txt`) |

Each refusal on the branch had the caret inside the chip after the press. In branch run 2 the press hit the chip,
the caret landed in `Hi there `, and ` yo` was appended, so a press on the chip alone does not refuse.

The tests commit (`9d3947b0`) adds the fixture `stealth-check/www/chip.html` and checks 266 to 268 to
`stealth-check/t_abx.py`. It removes or changes no test line, and the fix commit touches no test file
(`r1-coder/tests-diff.txt`). The first red run used a test that typed the wrong text into Shadow note. The tests
commit was amended before any push, and the red run repeated (`r1-coder/red-first/README.txt`, `r1-coder/red.txt`).

## Decisions made without you

- **Check the caret before the keys.** The issue suggests comparing the field's text before and after typing. The
  reproduction shows one cause, and abx can read it before any key, so a refusal sends the page no key. A compare
  after typing would first send the keys into the chip. A page that drops the text for another reason after the keys
  arrive, such as a cancelled `beforeinput`, still prints `ok`.
- **No second click.** `type` does not click elsewhere in the field after a refusal. SKILL.md says to run the same
  `type` again, since each click lands at a new random point in the field. On chip.html's Reply field, whose chip
  spans the whole band a click lands in, every run refuses. A follow-up issue is proposed for that case.

## Unproven or not exercised

- 12 focus and frontmost checks of the integration run: the screen was locked (`r1-coder/screen-state.txt`).
- Real chat and compose editors: no real site was used. The fixture's chips are bare `contenteditable=false` spans.

## Gates

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 1d057c9d (tests commit 9d3947b0 + the fix): 1034 passed, exit 0 | pass | `r1-coder/unit.txt` |
| integration t_abx.py on lane A ports (CDP 9344, web 8785) at 1d057c9d, screen locked: 266 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: r1-coder/screen-state.txt shows com.apple.loginwindow frontmost, and integration.txt lists 12 NOT-EXERCISED lines |
| issue proof, integration checks 266-268 (#228) in the full run: Reply and Shadow reply exit 1 `nothing typed (focus is on a part of the field that takes no text)` with no key and the text unchanged, 3 of 3; Note and Shadow note append ` tomorrow`, 3 of 3; Chip appends ` yo` in 2 of 6 loads and refuses with no key in 4, never `ok` with the field unchanged. The same three checks run alone also pass (Chip 3 appended, 3 refused) | pass | `r1-coder/integration.txt` |
| main vs branch, the same CLI reproduction on the issue's Chip field, 10 runs each (repro/repro.py): main 7 appended and 3 `ok` with the field unchanged, each of the 3 with the caret inside the chip after the press; branch 6 appended, 4 refused with no key, 0 `ok` unchanged, each refusal with the caret inside the chip | pass | `r1-coder/main-vs-branch.txt` |
| red: at the tests commit 9d3947b0 (main's code) checks 266 and 268 fail with main's output (exit 0 `ok`, keys sent, field unchanged; Chip unchanged in 3 of 6) and 267 passes, as it should on main | pass | `r1-coder/red.txt` |
| tests-untouched: git diff 9d3947b0 -- abx/tests stealth-check/t_abx.py at 1d057c9d is empty; the tests commit adds 60 lines to t_abx.py and the fixture chip.html and removes or changes no test line; no merge commits | pass | `r1-coder/tests-diff.txt` |
