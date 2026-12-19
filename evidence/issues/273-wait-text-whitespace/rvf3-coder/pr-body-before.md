Closes #273

## Why
`abx wait --text` should find text that is on the page when the string was copied from `abx snapshot`. Snapshot prints names with one space between words, but `wait` matched the raw innerText. A no-break space, a `<br>` or two table cells between the words made it wait the full timeout and exit 1.

## What changed
- `cmd_wait` collapses whitespace runs on both sides with one JS rule in the isolated world: `(' ' + TEXT_JS + ' ').replace(/\s+/g, ' ').includes(<json>.replace(/\s+/g, ' '))`. Listed frames use the same expression.
- RV2-1 fix (loop 5): the wanted string is no longer trimmed, so a space the agent types at its edge still asks for a word boundary. The page text gets a space at each end instead, so a line break copied at the page's start or end still matches (RV1).
- Merged origin/main. The #273 check moved to `ALL_CHECKS[230]`, because main's checks use 176 to 229.
- SKILL.md: any run of whitespace matches one space. DESIGN-abx.md, README (the unit suite needs `node`), DECISIONS.md.
- Tests: `abx/tests/test_wait_text.py`, `stealth-check/www/spaces.html` and one t_abx.py check, added lines. Changed test lines: `test_frames.py`'s fake regex (`2a11bfc2`, ruled accepted); `test_slow_page.py`'s fake (`d8783c10`) and the `ALL_CHECKS[230]` renumbering (`eca30258`) wait for the verifier's ruling.

## Scope
`abx text` output, snapshot naming and the other `" ".join(s.split())` copies stay as they are.

## Tradeoffs
Decisions made without you, recorded in DECISIONS.md and REPORT.md:
- The unit test runs the expression abx sends in `node`, so it checks what JS `\s` really matches. The unit suite now needs `node` on PATH.
- Text now matches across a line or cell boundary. A string copied from `snapshot` across U+0085 or U+001C to U+001F still misses, as on main.
- A space at an edge of the wanted string matches whitespace on the page or the page's start or end.

## Blast Radius
Only `wait --text`. In the 67-wait real-Chrome run, every string main finds is still found and no wait does worse than main. No new CDP method and no tell.

## Verification
Full evidence: [REPORT.md](https://github.com/danielphang/agent-browser/blob/issue/273-wait-text-whitespace/evidence/issues/273-wait-text-whitespace/REPORT.md).
- Real Chrome, 67 waits on main, the trimming head and the fix: 19 better than main, 48 the same, 0 worse. The 6 edge-space rows exit 1 on main, 0 with the trim and 1 with the fix (`c2-coder/compare.txt`).
- Snapshot names exit 1 after about 3.3 s on main and 0 in 0.12 s on the branch.
- Unit: 893 passed after the merge; the RV2-1 cases are red with the trim (`c2-coder/red.txt`). t_abx.py: 228 PASS, 0 FAIL; 9 focus checks not exercised because the screen was locked.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU

