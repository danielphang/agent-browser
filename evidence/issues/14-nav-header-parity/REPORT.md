Closes #14

# Issue #14: navigation-header parity (TELLS B8): `abx open` vs a clicked link vs a typed URL

**Scope: legs (a) `abx open` and (b) `abx click` on a link.** Leg (c), the same URL typed by hand, is out of scope:
#60 tracked it and was closed by the loop-3 triage (two judges: a capture by hand needs a person at an unlocked screen
and cannot change abx or the SKILL rule). The reference for "typed URL" is the Fetch Metadata spec's user-typed profile.

Round c2 (fresh coder, loop 3): rebased onto `origin/main` 9260b74 (V4-1), re-scoped R1 in TELLS.md and DECISIONS.md
(leg (c) out of scope instead of "pending"), deleted the struck-through question in DECISIONS.md (nit R3), and added a
unit test that pins `transitionType=typed`. Gates for every round: [gates.txt](gates.txt).

## What changed
- `stealth-check/server.py`: an optional 4th argument logs every GET's request headers, in the order sent, to JSONL.
- `stealth-check/t_abx.py`: three new gating "nav headers" checks.
  - `open` sends the typed-URL profile.
  - Same-tab and `target=_blank` link clicks send the link profile, with `same-origin` and a `Referer` set to the page clicked on.
  - `open` and click send the same header names in the same order, apart from `Referer`.
  - The raw headers are printed as INFO lines.
- `stealth-check/www/page2.html`: a same-tab link back to the probe page.
- `abx/tests/test_nav_headers.py`: `open` navigates with `transitionType=typed` (fails on a `link` mutant).
- `abx/abx/cli.py`: a comment only. `transitionType=typed` is load-bearing, because `link`/`address_bar` drop `Sec-Fetch-User`. No CDP method was added or removed, and the allowlist is unchanged.
- `skills/browser/SKILL.md`: "Click links, don't `open` them". `open` is only for a URL the user gave you.
- TELLS.md B8 and `hdr.fetch_meta.*` are now TESTED; the capture by hand is marked out of scope (#60 closed). DECISIONS.md records the result.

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
| Rebased onto main 9260b74: unit suite 474 passed (macOS) | pass | [c2-coder/rebased-tests.txt](c2-coder/rebased-tests.txt) |
| Rebased integration: 101 PASS, 0 FAIL; nav-header checks and main's #106 back checks pass | pass | [c2-coder/integration.txt](c2-coder/integration.txt) (lines 38-45) |
| Raw header log of the rebased run | pass | [c2-coder/integration/headers.jsonl](c2-coder/integration/headers.jsonl) |
| Unit: `open` sends `transitionType=typed`; a `link` mutant fails | pass | [c2-coder/unit-test-nav.txt](c2-coder/unit-test-nav.txt) |
| R1 re-scoped: TELLS/DECISIONS say leg (c) is out of scope (#60 closed) | pass | [c2-coder/rebase-and-r1.txt](c2-coder/rebase-and-r1.txt) |

## Unproven / not-exercised
- **Leg (c): the same URL typed by hand** is out of scope (#60, closed by triage). The reference is the Fetch Metadata
  spec's user-typed profile.
- **Integration focus checks** (launch restore, no steal, new-tab restore): not exercised, because the screen was
  locked. They are marked not exercised in [r2-verifier/integration.txt](r2-verifier/integration.txt) and [c2-coder/integration.txt](c2-coder/integration.txt) ([c2-coder/screen-state.txt](c2-coder/screen-state.txt)).
- **Remaining signal is behavioural:** many `open`s look like many typed URLs with no `Referer`
  (`beh.nav.referer_broken`). The SKILL rule "Click links, don't `open` them" mitigates this; nothing measures it.

## Deferred items (nits, not fixed)
- R2/V2: the typed-profile gate asserts only the launch `open`. Opens from a loaded page are correct in the raw log
  ([r2-verifier/integration-opens.txt](r2-verifier/integration-opens.txt)) but are not asserted (`nav_headers_checks` in `t_abx.py`).
- R4: section 9b in `t_abx.py` does not check the exit code of the "Probe home" click. A failed click only shows up as a
  mismatch after the wait.

## Decisions made without the user
- No change to how `open` navigates. The measurement shows it already matches the typed-URL profile.
- The reference for "typed URL" is the Fetch Metadata spec profile; the capture by hand (leg c) is out of scope since
  triage closed #60.
- Rebase (c2): the #14 checks moved to `ALL_CHECKS[99..101]` (main now uses 46-48), and section 9b runs before main's
  #106 9a with one `abx back` after it, so 9a still starts on page2.html. These are changed test lines for the
  verifier to rule in DECISIONS.md ([c2-coder/tests-diff.txt](c2-coder/tests-diff.txt)).
