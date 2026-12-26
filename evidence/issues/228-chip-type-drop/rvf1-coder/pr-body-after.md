Closes #228

## Why
`abx type` printed `ok` when its keys inserted nothing. A click on a mention chip (a `contenteditable=false` span in an editor) can leave the caret inside the chip, where Chrome inserts no key. On the issue's Chip field, main did this in 3 of 10 runs.

## What changed
- After the end chord or the clear, `type` asks `CHIP_CARET_JS` (`abx/abx/page.py`) for the focused editor's text when its caret sits in a `contenteditable=false` part. It sends the keys, asks again, and exits 1 `nothing typed (focus is on a part of the field that takes no text)` when the text reads the same.
- A page that inserts the keys itself from keydown gets them, as on main. The first round refused there before any key (verifier finding V228-1), so this fix wave replaced that check and `FOCUS_JS` is main's again.
- `skills/browser/SKILL.md`: after this error, run the same `type` once more, and after a second refusal stop and report it (V228-2). `DESIGN-abx.md` describes the check.
- Fixture `stealth-check/www/chip.html` (with a Keys field that inserts keys itself), integration checks 266 to 269, unit tests in `test_type.py`.

## Scope
One JS constant and three lines in `cmd_type`. No new CDP method and no new input. Inputs, textareas and editors whose caret sits in editable text get the same keys and print the same result as on main.

## Tradeoffs
Decisions made without you:
- A refused `type` sends its keys into the chip first, as main did. Only the editor's text after the keys tells a page that inserts them itself from one where Chrome inserts nothing.
- The compare runs only with the caret in a `contenteditable=false` part, so a cancelled `beforeinput` elsewhere still prints `ok`, as on main.
- No second click. An editor whose chip covers the click band refuses every time; a follow-up issue is proposed.

## Blast Radius
Every `type` asks the page one more isolated-world question than main, after the chord or the clear and before the first key: a `DOM.resolveNode` and a `Runtime.callFunctionOn` (`evidence/issues/228-chip-type-drop/rvf1-coder/calls.txt`). With the caret in a `contenteditable=false` part, it asks again after the keys.

## Verification
- Hunt page, 11 editor shapes, 52 runs per side: main printed `ok` with nothing typed in 29 runs, the branch in none. Both typed into the keydown editor 5 of 5.
- Red at the first round's code: two unit cases and checks 266, 268 and 269 fail.
- Unit suite 1037 passed. Integration 267 PASS, 0 FAIL, 12 not exercised (screen locked).
- Five changed lines in `t_abx.py` (checks 266 and 268 now expect the keys before the refusal): the verifier (r2) ruled them accepted in `DECISIONS.md`.

Report and raw files: [REPORT.md](https://github.com/danielphang/agent-browser/blob/issue/228-chip-type-drop/evidence/issues/228-chip-type-drop/REPORT.md)

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU

