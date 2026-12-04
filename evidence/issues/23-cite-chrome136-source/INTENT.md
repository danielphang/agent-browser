# Issue #23 — Cite the source for "Chrome 136+ refuses the debugging port on the default profile"

- **Goal**: README and DECISIONS.md (and TESTS.md, which repeats the claim) link the source for the Chrome 136+
  restriction — Chrome's announcement "Changes to remote debugging switches to improve security"
  (https://developer.chrome.com/blog/remote-debugging-port) — instead of an unsourced "[UNTESTED, per Chrome
  announcement]". The claim is never tested against the user's real profile.
- **Out of scope**: abx code, tests, launching any Chrome, any real website. PLAN.md (historical plan) is left as is.
- **Done when / proof**: doc diff (`r1-coder/doc-diff.txt`) shows the link in README.md, DECISIONS.md and TESTS.md;
  grep shows no unsourced mention left (`r1-coder/grep-claim.txt`); a local, read-only grounding check finds Chrome's
  own refusal message ("DevTools remote debugging requires a non-default data directory") in the installed Chrome
  binary without running it (`r1-coder/chrome-binary-string.txt`); unit suite green; no test file changed.
  Link reachability is `not-exercised` (no real websites in this loop).
- **Tier**: small, docs-only (no failing test possible for prose).
