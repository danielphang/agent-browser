# #186 README, DESIGN-abx.md, TELLS.md and tests/CONTRACT.md state facts the code no longer matches

**Goal.** A contributor who reads the project docs gets what the code does today. Now they read that `upload` and
per-window pacing caps are non-goals (both shipped, #8 and #12), that non-ASCII text is refused (#10 types it), that
CI runs on macOS (it runs on Ubuntu and skips the one test that needs a Mac's Chrome data dir), and that the test
contract adopts a lone orphan tab, which the code forbids because it would take over a user's tab. TELLS.md claims
mitigations that do not exist: a non-default port, wheel easing, and one in-flight act per domain.

**Smallest change.** Docs only. Rewrite each line the issue cites to what the cited code does, and drop the numbers
that drift (line count, CDP method count) instead of updating them. TELLS D4 says "one in-flight action per domain"
too; the issue's grep matches it, so it is fixed with B6. A7 drops "non-default port"; the default stays 9222.

**Out of scope.** Code and test code. Doc lines the issue does not cite (other drift goes to a new issue). Moving the
default port. The CONTRACT.md ruling: CONTRACT.md sits in `abx/tests/`, so the r1 verifier rules its changed rows in
DECISIONS.md, not the coder.

**Done when / proof.**
- `grep -n "950 lines\|19 CDP\|macOS runner\|bin/agent-chrome\|elementFromPoint in isolated\|non-default port\|with easing\|one in-flight" README.md DESIGN-abx.md TELLS.md` prints nothing (exit 1).
- Every CONTRACT.md row's parameter list equals `inspect.signature` of the code, and the `pick_new_tab` row no longer
  adopts an orphan (`check_contract.py` in r1-coder: fails on main, passes on the branch).
- Each issue bullet is checked line by line against the cited code (`bullets.md` in r1-coder, one row per bullet:
  old text, new text, code line).
- Unit suite green; no test code (`abx/tests/*.py`, `stealth-check/t_abx.py`) changed.

**Tier.** small (docs only, no CDP method, no input or stealth behaviour).
