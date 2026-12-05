# Issue #2: name the covering element and its close button in covered-click errors

**Outcome: abandoned. The PR is left as a draft and not merged.** After 3 coder/verifier rounds (the loop cap), the round 3
verifier still had a blocking finding (F1). On a page where main correctly said `covered by div`, the branch now names an
unrelated dialog, which sends the agent the wrong way. No reviewer stage ran. See `POSTMORTEM.md`.
All gates: `gates.txt`.

## What changed (branch `issue/2-name-covering-dialog`, code head f47186e)
- `abx/abx/page.py`: a new pure function, `describe_cover(nodes, hit)`. `Tab.cover` calls it only on the error path,
  using `Accessibility.getFullAXTree`. That method is already allowlisted for `snapshot`, so there is no new CDP method
  and no new tell. The error now reads `covered by <role> "<name>" (close: eN)` when it can name the cover. If not, it
  stays `covered by <tag>`.
  - Round 2 change: only on-screen covers that do not hold the target.
  - Round 3 change: a page-wide dialog is named only when the hit node spans the viewport (it is treated as a backdrop),
    and never the target's own dialog.
- Tests: `abx/tests/test_cover.py` (+49 lines, 0 removed). Integration: 3 new checks in `stealth-check/t_abx.py` on the
  new local page `stealth-check/www/modal.html`.
- Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `DECISIONS.md`, `skills/browser/sites/baylandsgolflinks.com.md`.

## Proof (last round, r3-verifier at f47186e)
| check | result | evidence file |
|---|---|---|
| unit suite: 143 passed | pass | r3-verifier/unit.txt |
| allowlist + cover tests pass; the only CDP method in the diff is `Accessibility.getFullAXTree`, which was already allowlisted | pass | r3-verifier/allowlist-cover.txt, r3-verifier/cdp-methods-in-diff.txt |
| tests only added to since the tests commit bdd2014 (0 lines removed) | pass | r3-verifier/test-diff.txt |
| integration: the error names dialog "2027 Links Card" (close: e95); the close ref closes it; the link click then lands; 0 mousedowns reach the link while it is covered | pass | r3-verifier/integration.txt (lines 36-38) |
| integration: the honeypot still says `covered by div` | pass | r3-verifier/integration.txt (line 22) |
| local modal in a throwaway Chrome: the error names the dialog and its close ref; the retry lands; main says `covered by div` | pass | r3-verifier/edge-cases-branch.txt, r3-verifier/edge-cases-main.txt, r3-verifier/shot-modal.png |
| r2 V5/V6 pages (chatwidget, indialog, indialog2) now say `covered by div` | pass | r3-verifier/edge-cases-branch.txt |
| **F1 (blocking)**: target has pointer-events:none inside a full-height wrapper, plus a visible cookie dialog. The error names `dialog "Cookie preferences" (close: e148)`. Closing it does not help (`covered by div`). Main says `covered by div` | **fail** | r3-verifier/edge-cases-branch.txt (=== penone), r3-verifier/edge-cases-main.txt, r3-verifier/repro_f1.txt, r3-verifier/shot-penone.png |
| **F3 (should-fix)**: on a page with a layout scrollbar the backdrop is not recognised (backdrop.right=1185 < innerWidth=1200), so the error falls back to `covered by div` | **fail** | r3-verifier/scrollbar-measure.txt |
| **F2 (nit)**: a full-page loading veil plus a chat widget names `dialog "Chat with us"`; closing it does not help | **fail** | r3-verifier/edge-cases-branch.txt (=== loading), r3-verifier/shot-loading.png |

## Unproven / not-exercised
- 3 integration focus checks (launch restore, no focus steal, new-tab restore). They could not run because the screen was
  locked (`frontmost=com.apple.loginwindow`). They are unrelated to this change. File: r3-verifier/integration.txt (lines 4, 50, 52).
- Reviewer stage: not run, because the verifier gate never passed.
- No real-site acceptance run (none allowed in this loop).

## Deferred should-fix / follow-ups
- F1 fix (one condition): use the backdrop fallback only when the hit node itself is the cover and does not hold the
  target. Add a unit case: hit = target's ancestor, backdrop=True, unrelated dialog -> None. (r3-verifier/verdict.json F1.fix)
- F3 fix: compare against `documentElement.clientWidth/clientHeight` instead of `innerWidth/innerHeight`.
- F2: filed as a follow-up issue. Restrict the page-wide fallback to aria-modal / modal `<dialog>`.
- Native `showModal()` dialog over a link: click returns `ok` but does nothing. This is already on main. Filed as a
  follow-up issue (r1-verifier/baseline-vs-branch.txt, r1-verifier/native-after-click.png).

## Decisions made without the user
- Close controls are recognised by name only (close/dismiss/×/✕/X/no thanks/not now/maybe later), and abx never clicks
  them itself (DECISIONS.md, "Covered-click errors name the cover").
- The page-wide "any dialog behind a backdrop" fallback was added in round 3. It is the heuristic that produced F1/F2.
- Abandoned rather than ruling past the cap: a blocking finding that misleads the agent cannot be ruled acceptable,
  and the round 1 to 3 history shows each fix of this fallback opened a new misattribution path.
