title: fix(type): type emoji and symbols newer than Python's Unicode tables (#279)
state: OPEN draft: false head: 06cb6520666635db1843c5f208f105ca7632d315
---
Closes #279

## Why
`abx type` refused any character newer than the Unicode tables of the Python running abx. On CPython 3.13
`abx type e30 "so tired 🫩"` exited 2 with a false "not a single printable character", though Chrome 158 inserts it.
The riyal sign U+20C1 failed the same way, and on Python 3.11 so did 2022 emoji. An agent would strip user text.

## What changed
- `key_for_char` (`abx/abx/human.py`) refuses by Unicode category: Cc, Cf, Cs, Co, Zl, Zp. It no longer asks
  `str.isprintable()`, which calls every code point Python does not know (Cn) unprintable. Cn now types like 😀:
  one keyDown with `text`, `code ""`, keyCode 0. `DESIGN-abx.md` and `DECISIONS.md` say what is refused and why.
- The branch merges main at c47404ed. Main gives `ALL_CHECKS[186]` to another check, so this PR's integration check
  passes its name as text, and `abx/tests/test_it_check_sites.py` fails when one check name has two call sites.

## Scope
Only the accept/refuse rule. Unchanged: the #10 event shape (TELLS C15), the error text, the ZWJ and Co refusals.
Private-use refusal and SKILL.md's incomplete refusal list are filed as #303 (main behaves the same).

## Tradeoffs
Python cannot tell a character assigned after its tables from one never assigned, so noncharacters and
never-assigned code points (also Cn) now type as asked. Rejected: a `unicodedata2` dependency, a noncharacter guard.
The open by-name PR (#480) also counts names passed as text; once it merges, it covers the new unit test.

## Blast Radius
Text validation in `abx type`, and in `abx press` of one character (from main, same rule): `abx press 🫩` sends what
`abx press 😀` sends. No new CDP method, no new event shape, no launch or focus code touched.

## Verification
Evidence, checks table and decisions: [REPORT.md](https://github.com/danielphang/agent-browser/blob/issue/279-type-unknown-unicode/evidence/issues/279-type-unknown-unicode/REPORT.md).
- Integration after the merge: the #279 check passes under its own name, `so tired 🫩 ⃁` lands exactly, new
  characters as `code ""`/keyCode 0, all trusted `insertText`; 303 PASS, 0 FAIL. Main c47404ed: 302 PASS, 0 FAIL,
  and no check passes there and not on the branch. Not exercised: 20 focus and prerender lines (screen locked).
- Unit: 1200 passed on macOS after merging main. A revert of the predicate fails the noncharacter cases on CPython
  3.11, 3.13 and 3.14. The new check-site test fails a merge that puts this check's name ahead of main's.
- Test changes: one line ruled encoding-only in loop 4. Two from loop 6 (the name-keyed call, the merge's
  `ALL_CHECKS` resolution) ruled accepted in `DECISIONS.md` by the loop 6 verifier.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU

