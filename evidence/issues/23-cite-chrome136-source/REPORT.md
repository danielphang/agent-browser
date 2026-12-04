Closes #23

## What changed
Docs only. The Chrome 136+ claim ("Chrome refuses `--remote-debugging-port` on the default user-data dir") now links its source, Chrome's announcement "Changes to remote debugging switches to improve security" (https://developer.chrome.com/blog/remote-debugging-port), where it used to be tagged `[UNTESTED, per Chrome announcement]` with no link:
- `DECISIONS.md:8-11`: the tag is now `[SOURCE: <link> ...]`, the same convention used elsewhere in the file. It also points to local evidence that the installed Chrome binary contains the refusal message.
- `README.md:97` ("Using a different Chrome profile") and `TESTS.md:43` ("Not yet tested") link the announcement.
- No abx code, test, allowlist or CDP change.

## Proof
| check | result | evidence file |
|---|---|---|
| Gates for all verdicts (coder, verifier, reviewer): pass | pass | evidence/issues/23-cite-chrome136-source/gates.txt |
| Link present in DECISIONS.md, README.md, TESTS.md; committed text read back | pass | r1-verifier/committed-text.txt |
| No unlinked `[UNTESTED, per Chrome announcement]` left outside evidence (only historical PLAN.md:72) | pass | r1-verifier/grep-claim.txt |
| Markdown link syntax parses to the cited URL | pass | r1-verifier/link-syntax.txt |
| Installed Chrome 158 binary contains "DevTools remote debugging requires a non-default data directory. Specify this using --user-data-dir." (read-only grep, no profile opened) | pass | r1-verifier/chrome-binary-string.txt |
| `[SOURCE: ...]` is an existing DECISIONS.md convention | pass | r1-review/doc-lines.txt |
| Only .md and evidence files changed; no test file touched | pass | r1-verifier/test-diff.txt, r1-review/scope.txt |
| Unit suite (109 passed), run by the verifier and the reviewer | pass | r1-verifier/unit.txt, r1-review/unit.txt |
| Unit suite on the branch rebased onto origin/main 5e2bb37 (109 passed) | pass | rebased-tests.txt |

(Paths are relative to `evidence/issues/23-cite-chrome136-source/`.)

## Unproven / not-exercised
- The cited URL was not opened, because this loop allows no real websites. It and its title come from the agents' prior knowledge. **Please open the link once.**
- Whether Chrome really refuses the port on the default profile was not tested. This is by design: the issue forbids running against the real profile. The claim rests on the announcement and on the refusal string found in the binary.
- No tests-first red run, since there is no code to test.

## Deferred should-fix items
None. Two reviewer nits and one verifier nit were not applied:
- R1: DECISIONS.md:11 points to the evidence directory, not to `r1-verifier/chrome-binary-string.txt`.
- R2: the TESTS.md:43 bullet sits under "Not yet tested (open)" even though it will never be tested. It could be deleted.
- V1: the coder's `r1-coder/grep-claim.txt` was captured before the last wording edit. The verifier's re-run replaces it.

## Decisions made without you
- The source is also linked in TESTS.md, which repeats the claim. PLAN.md (a historical plan) was left as is.
- The URL was cited without checking that it loads.
- The PR was merged with nits outstanding, under the burn-down merge rule.
