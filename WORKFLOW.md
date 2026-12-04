# Build workflow (abx + browser skill)

Shape: design ↔ design-reviewer → test-writer (failing tests) → coder ↔ verifier → code-reviewer ↔ coder (re-verified)
→ naive-agent acceptance on the real site → user walkthrough.
Each stage is a separate agent with fresh context; nobody verifies or reviews its own work. Loops are capped at 3 rounds;
past that the orchestrator decides and logs why in DECISIONS.md.

## Rules for every agent
- **Evidence, not verdicts.** Every claim of pass/fail cites a file under `evidence/` holding the raw output
  (command, exit code, stdout/stderr, probe-log lines, screenshots). "Looks fine" without a file is not evidence.
- Tests are written before code by the test-writer. The coder may not weaken, skip or delete a test; if a test is wrong,
  say so in the report and the orchestrator decides.
- The real site (baylandsgolflinks.com and its booking provider) is hit only in acceptance runs (≤ 2 total). All
  iteration happens against the local probe page (`stealth-check/`).
- No pip; Python via uv. Don't touch the user's daily Chrome or its profile dirs.

## Evidence layout
```
evidence/
  NN-<stage>-r<round>/            e.g. 03-verify-r1/
    REPORT.md                     what was run, result per check, links to the raw files below, open issues
    <check>.txt                   raw command + exit code + output (use `script`/tee; never paraphrase)
    probe-<check>.jsonl           probe page log lines relevant to the check
    *.png                         screenshots
REPORT.md                         final user-facing report: what was built, what was proven (with links), what is untested
```
Each stage's REPORT.md starts with: stage, round, agent role, date, inputs read, verdict (PASS / FAIL / PARTIAL), and a
checks table `| check | result | evidence file |`.
The orchestrator spot-checks raw files against every REPORT.md before advancing, and records the spot-check in
`evidence/INDEX.md` (one line per stage round: verdict, spot-check result, next step).

Codified as a reusable skill: `dev-skills/devel-workflow/SKILL.md` (`/devel-workflow`), which adds Issue and
Burn-down modes and moves new evidence to `evidence/issues/<N>-<slug>/`.
