Closes #14

# Issue #14: navigation-header parity (TELLS B8): `abx open` vs a clicked link vs a typed URL

**Status: left open as a draft. Not merged.** The last verifier gate (rf2-verifier) and the last reviewer gate
(r3-review) are both `fail`, on one should-fix finding, R1: no issue tracked leg (c), the URL typed by hand.
Only the orchestrator could file that issue, so no coder wave could fix it. The gatekeeper has now filed it as
**#60**. Two steps remain before this can merge:
1. A coder adds four `#60` citations: TELLS.md:31, TELLS.md:84, DECISIONS.md:83, and the follow-up line of this PR body.
2. A verifier re-checks R1.

No code, test or behaviour finding is open. Gates for every round: [gates.txt](gates.txt).

## What changed
- `stealth-check/server.py`: an optional 4th argument logs every GET's request headers, in the order sent, to JSONL.
- `stealth-check/t_abx.py`: three new gating "nav headers" checks.
  - `open` sends the typed-URL profile.
  - Same-tab and `target=_blank` link clicks send the link profile, with `same-origin` and a `Referer` set to the page clicked on.
  - `open` and click send the same header names in the same order, apart from `Referer`.
  - The raw headers are printed as INFO lines.
- `stealth-check/www/page2.html`: a same-tab link back to the probe page.
- `abx/abx/cli.py`: a comment only. `transitionType=typed` is load-bearing, because `link`/`address_bar` drop `Sec-Fetch-User`. No CDP method was added or removed, and the allowlist is unchanged.
- `skills/browser/SKILL.md`: "Click links, don't `open` them". `open` is only for a URL the user gave you.
- TELLS.md B8 and `hdr.fetch_meta.*` are now TESTED, with "hand-typed capture pending". DECISIONS.md records the result.

**Result:** `abx open` (CDP `Page.navigate`, transitionType=typed) sends the following on Chrome 158:
`Sec-Fetch-Site: none`, `-Mode: navigate`, `-Dest: document`, `-User: ?1`, `Upgrade-Insecure-Requests: 1`, and no
`Referer`. This is the Fetch Metadata profile of a user-typed URL. The header names and order are the same as a
link click apart from `Referer`. No change to abx behaviour was needed.

## Proof
| check | result | evidence file |
|---|---|---|
| Red: nav-header checks fail before the server logs headers (tests commit ac6d5e2) | pass | [r1-coder/red.txt](r1-coder/red.txt) |
| Integration: `open` sends the typed-URL profile | pass | [r2-verifier/integration.txt](r2-verifier/integration.txt) (line 33) |
| Integration: link click sends `same-origin` + `Referer` | pass | [r2-verifier/integration.txt](r2-verifier/integration.txt) (line 34) |
| Integration: same header names and order for open and click, apart from `Referer` | pass | [r2-verifier/integration.txt](r2-verifier/integration.txt) (lines 35-38, raw headers) |
| Raw header log of the integration run | pass | [r2-verifier/integration/headers.jsonl](r2-verifier/integration/headers.jsonl) |
| Side-by-side diff of 3 opens vs 2 clicks | pass | [r1-coder/nav-diff.txt](r1-coder/nav-diff.txt) |
| Every `open` in the run (launch, from a loaded page, slow, challenge) sends the typed profile | pass | [r2-verifier/integration-opens.txt](r2-verifier/integration-opens.txt) |
| Cross-origin `open` and `open` from a page send the typed profile | pass | [r1-verifier/mutation/results.json](r1-verifier/mutation/results.json) |
| Mutation: `transitionType=link`/`address_bar` drops `Sec-Fetch-User`, so the gate discriminates | pass | [r1-verifier/mutation/results.json](r1-verifier/mutation/results.json), [r1-verifier/mutation/headers.jsonl](r1-verifier/mutation/headers.jsonl) |
| Extra paths: form GET via Enter, 301-redirecting link and `open` | pass | [r2-verifier/extra/run.txt](r2-verifier/extra/run.txt), [r2-verifier/extra/order-compare.txt](r2-verifier/extra/order-compare.txt) |
| Unit suite: 160 passed (latest run) | pass | [rf2-verifier/pytest.txt](rf2-verifier/pytest.txt) |
| Tests unchanged since tests commit ac6d5e2 | pass | [r3-review/diff-checks.txt](r3-review/diff-checks.txt) |
| No CDP call added or removed | pass | [r3-review/diff-checks.txt](r3-review/diff-checks.txt) |
| No code change since r2-verifier's run | pass | [rf2-verifier/r1-recheck.txt](rf2-verifier/r1-recheck.txt) |
| R1: a follow-up issue tracks leg (c) and is cited in the PR, TELLS and DECISIONS | **fail** at rf2/r3; issue now filed as #60, citations not yet added | [rf2-verifier/r1-recheck.txt](rf2-verifier/r1-recheck.txt), [r3-review/r1-recheck.txt](r3-review/r1-recheck.txt) |

## Unproven / not-exercised
- **Leg (c): the same URL typed by hand into the omnibox.** It was not captured, because the screen was locked
  (frontmost=com.apple.loginwindow, [r2-verifier/screen-state.txt](r2-verifier/screen-state.txt)). Until it is,
  the reference is the Fetch Metadata spec's user-typed profile. Tracked in **#60** (needs-user).
- **Integration focus checks** (launch restore, no steal, new-tab restore): not exercised, because the screen was
  locked. They are marked NOT EXERCISED in [r2-verifier/integration.txt](r2-verifier/integration.txt).
- **Remaining signal is behavioural:** many `open`s look like many typed URLs with no `Referer`
  (`beh.nav.referer_broken`). The SKILL rule "Click links, don't `open` them" mitigates this; nothing measures it.

## Deferred items (nits, not fixed)
- R2/V2: the typed-profile gate asserts only the launch `open`. Opens from a loaded page are correct in the raw log
  ([r2-verifier/integration-opens.txt](r2-verifier/integration-opens.txt)) but are not asserted (`t_abx.py:238-240`).
- R3: DECISIONS.md:78 keeps the answered question as a struck-through line above the answer. That line can be deleted.
- R4: `t_abx.py:612-613` does not check the exit code of the "Probe home" click. A failed click only shows up as a
  mismatch after the wait.

## Decisions made without the user
- No change to how `open` navigates. The measurement shows it already matches the typed-URL profile.
- The reference for "typed URL" is the Fetch Metadata spec profile until a capture by hand exists (#60).
- The gatekeeper filed **one** follow-up issue (#60) for leg (c). The other five drafts from the loop described the
  same capture, so they were skipped as duplicates.
- The PR was not merged, because the last verifier and reviewer gates are `fail`. The gatekeeper did not overrule
  the gates, even though the failed check was about filing an issue and not about code.
