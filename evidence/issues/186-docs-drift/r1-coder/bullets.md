# #186 line by line

Each bullet of the issue. File:line is main at 14bb58a (the issue cites eb74eca; lines matched or are noted). "Code"
is the line the new text was checked against at this head. Runtime evidence for each fact is in `code-facts.txt`,
`pacing-overlap.txt` and `branch-contract.txt` in this folder.

| # | Doc line (main) | Was | Now | Code |
|---|---|---|---|---|
| 1 | README.md:10-11 | `~950 lines`, `uses 19 CDP methods` | no line count; "a short CDP allowlist, enforced by a unit test" | `wc -l abx/abx/*.py` = 1842; ALLOW = 24 methods + 2 events (`code-facts.txt`) |
| 2 | README.md:152 | "Both scripts" after three | "These scripts" | t_abx.py:41, t_profiles.py:25, t_upload.py:25 all use `$ABX_IT_BASE` |
| 3 | README.md:155 | CI on a "macOS runner" | Ubuntu; skipped when only Markdown or `evidence/` change; skips the one Mac-only test, so run units locally | .github/workflows/test.yml:7,10,18; test_profiles.py:95 `skipif` |
| 4 | DESIGN-abx.md:5 | `upload` among out-of-scope later steps | `upload` dropped from that list | DESIGN-abx.md "abx upload" section (#8); cli.py `upload` parser |
| 5 | DESIGN-abx.md:254-256 (issue: 250-252) | non-goals list `upload` and per-window pacing caps (D1) | both dropped | pace.py:19 `DEFAULT_CAPS`, :90-112 `before`; `upload` (#8) |
| 6 | DESIGN-abx.md:63-66 | records a bundle id, restores once with `open -b`, [UNTESTED] | records pid + bundle; for 2 s gives the front back whenever our Chrome took it, `open -b` or JXA by pid when that app is another Chrome; [TESTED #4] citing DECISIONS.md "No focus stealing" | chrome.py:22-26 `frontmost`, :54-60 `activate_cmd`, :63-69 `restore_front`, :93-96 the 2 s loop; DECISIONS.md:54-56 |
| 7 | DESIGN-abx.md:39 | cdp.py line without event handlers or `event()` | names both, with #11 dialogs and #8 file chooser | cdp.py:16-17 `handlers`/`events`, :54-62 `_on_event`, :64-72 `event` |
| 8 | DESIGN-abx.md:134 | hit test is `elementFromPoint(point)` | the node `DOM.getNodeForLocation` hit-tests at the point | page.py:590 (the `elementFromPoint` at page.py:45-50 is the stacked-modal check, not the click hit test) |
| 9 | DESIGN-abx.md:162 | "Characters outside the table → error" | accented Latin on its base key; other printable chars with `code ""`, keyCode 0; non-printable is a usage error (exit 2) | human.py:65-83 `key_for_char`; cli.py:114 `checked(...)`; `code-facts.txt` (`abx type e1 $'a\tb'` exit 2) |
| 10 | TELLS.md:10 A1 | "Chrome launched by `bin/agent-chrome`" | "launched by abx (`chrome.ensure`: `open -na` with exact flags)" | no `bin/` dir; chrome.py:77-85 `ensure` |
| 11 | TELLS.md:16 A7 | mitigation "non-default port" | dropped; says the port is the default 9222 unless `ABX_PORT` or a named profile sets another | cli.py:154 default `"9222"`; DECISIONS.md #186 entry |
| 12 | TELLS.md:31 B6 | "pacing: one in-flight per domain" | "skill: one agent per site; pacing staggers act starts on a domain, but a slow act can still overlap the next" | pace.py:90-112 (slot reserved under the lock, released before the act); `pacing-overlap.txt`; skills/browser/SKILL.md:265 |
| 13 | TELLS.md:49 C7 | "mouse-wheel steps with easing" | "80–120 px, 30–90 ms apart (uniform, no easing)" | human.py:135-141 `scroll_steps` |
| 14 | TELLS.md:73 D9 | "`elementFromPoint` in isolated world" | "`DOM.getNodeForLocation`" | page.py:590 |
| 15 | abx/tests/CONTRACT.md:37 | `Pacer.response (domain, status)` | adds `landed_domain`; holds/resets both, returns the longest wait | pace.py:126-144 |
| 16 | abx/tests/CONTRACT.md:60 | `pick_new_tab` adopts a lone orphan | never an orphan | chrome.py:105-109; DESIGN-abx.md:70-71; `branch-contract.txt` last row |
| 17 | abx/tests/CONTRACT.md:43 | `format_snapshot` without `find`/`on_screen`/`frames` | signature lists all three; return cell says what each does | page.py:230-285 |
| + | TELLS.md:68 D4 (not in the issue's list) | "one in-flight action per domain" | same correction as B6 | as row 12; the issue's Done-when grep matches this line |

Not changed: `elementFromPoint` at page.py:45-50 (stacked-modal check, described correctly at DESIGN-abx.md:145-147 on main, :149-151 on the branch).
