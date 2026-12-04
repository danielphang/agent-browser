---
name: devel-workflow
description: This project's build workflow. Restate the intent, then take a task, a GitHub issue, or the whole open-issue backlog through tests-first, coder and independent verifier, code review and acceptance, producing an evidence report that proves each change works, looping until it does. Use when the user runs /devel-workflow or asks to build, fix or burn down issues "with the workflow".
argument-hint: "<task in words | #<issue> | burn-down [--max N]> [--hands-off] [--tier small|standard|high]"
disable-model-invocation: true
---

# devel-workflow

You are the orchestrator. You brief every agent, read what it wrote, run the mechanical checks yourself and decide
every gate. Agents never hand work to each other. You write no production code yourself; coders do.

Request: $ARGUMENTS

This is the workflow that built abx (design → tests → code ↔ verify → review → acceptance; ran about 1 h 50 min
unattended, see `evidence/INDEX.md`), adapted from the `spec-factory` design and extended for GitHub-sourced work.

## Step 0 — say back the intent (always, before any tool that changes anything)

Tell the user, in your own words and in at most ten lines:

- **Goal**: what will be true when this is done.
- **Out of scope**: what you will not touch.
- **Done when / proof**: the concrete evidence that will prove it works (which test, which command against what,
  which screenshot or log line). If you cannot name the proof, the task is not understood yet.
- **Plan**: mode, tier, and anything you will need from the user (a login, an unlocked screen, an external site).

Then continue without waiting, unless the request is ambiguous in a way that changes what gets built — then ask
once. With `--hands-off`, never wait; take the conservative option and log it.

## Modes

| Argument | Mode | Ends in |
|---|---|---|
| a task in words | **Build** (all stages below) | one PR |
| `#N` | **Issue**: one GitHub issue | one PR that `Closes #N` |
| `burn-down [--max N]` | **Burn-down**: Issue mode over the open backlog | up to N PRs (default 20) |

## Principles

1. **Prove it works, with evidence.** Every change ends with an evidence folder containing raw output — the command,
   its exit code, stdout/stderr, log lines, screenshots — that shows the new behaviour working in the real thing,
   not only that unit tests pass. A claim with no file behind it does not count. Agents sometimes report success that
   did not happen; a raw file is cheap to check.
2. **If it doesn't work, loop until it does** — coder fixes, verifier re-checks — up to 3 rounds per loop. Round 3
   uses a fresh coder (the first is anchored on its approach). Past the cap: decide and log why in `DECISIONS.md`, or
   abandon (below). Never weaken a test or a check to get green.
3. **Nobody checks their own work.** Coder, verifier, reviewer and acceptance agent are separate fresh agents.
4. **State lives in files** (evidence folders, ledger, issues), so a cold reader — or a resumed run — can follow it.
5. **Prefer a mechanical check to an agent.** Tests, diffs and scripts decide what they can.
6. **Scale to the tier.** Ceremony that catches nothing is cost.
7. **Prefer deletions over additions.** A fix that removes code beats one that adds it; reviewers say so.

## Project rules (every agent's brief includes these)

- Python via `uv` only; never pip. Unit tests: `cd abx && uv run pytest -q`. Integration:
  `uv run --project abx python stealth-check/t_abx.py` (throwaway Chrome on 9335 + local probe page).
- All iteration happens against the local probe (`stealth-check/`). A real website is used only in an acceptance
  run, at most 2 per task, never to "check something" mid-build. New external sites need the user's OK.
- Never touch the user's everyday Chrome or its profiles. The agent Chrome (`~/.agent-chrome`, port 9222) is for
  acceptance runs only; tests use throwaway profiles.
- Never book, buy, log in or enter personal data on a real site.
- Every CDP method abx uses must be on the allowlist in `abx/tests/test_allowlist.py`; adding one is a design
  decision the orchestrator records, with the tell it might create (`TELLS.md`).
- A check that cannot run (e.g. the screen is locked: frontmost app is `com.apple.loginwindow`) is `not-exercised`,
  never `pass`.

## Where evidence goes

```
evidence/
  INDEX.md                         ledger: one line per stage round — verdict, what you spot-checked, next step
  issues/<N>-<slug>/               Issue mode (Build mode: evidence/<run>/ with the same inside)
    INTENT.md                      step 0, as said to the user
    r<round>-<role>/               e.g. r1-coder/, r1-verifier/, r1-review/
      verdict.json                 per references/verdict.schema.json
      *.txt *.jsonl *.png          raw outputs the verdict points at
    REPORT.md                      the evidence report: proof it works, checks table, unproven items
```

`REPORT.md` is for the user and for you: what changed, then a `| check | result | evidence file |` table where
every row links a raw file, then what is unproven or `not-exercised`. It is pasted into the PR description.

## Gates

Each agent writes `verdict.json` (`references/verdict.schema.json`). Findings are `blocking`, `should-fix` or `nit`;
checks are `pass`, `fail` or `not-exercised`. Derive the gate with
`python3 ${CLAUDE_SKILL_DIR}/scripts/gate.py <verdict.json>` (0 pass · 10 pass-with-fixes · 20 fail · 2 invalid — a
claim without evidence is invalid). Before advancing, open at least one raw file the verdict cites and confirm it
says what the verdict claims; write the ledger line.

## Issue mode (one issue → one PR)

1. **Read** the issue and the code it touches. Step 0 to the user; save it as `INTENT.md`. Pick the tier:
   *small* (one module, easy to undo — most issues), *standard*, *high* (a new CDP method, input/stealth behaviour,
   persisted state, anything on a real site).
2. **Branch** `issue/<N>-<slug>` from an up-to-date `main`.
3. **Tests first** (standard/high: a separate test-writer agent; small: the coder writes the failing test first and
   saves the red run). Commit the tests; that commit is the baseline.
4. **Coder** implements. You then run, and save: the full unit suite, the integration test when the change touches
   browser behaviour, and `git diff --name-only <tests-commit> -- abx/tests stealth-check/t_abx.py` (a changed test
   is `blocking` unless you ruled the test wrong in `DECISIONS.md`).
5. **Verifier** (fresh agent) tries to break it and produces the **proof**: exercises the real behaviour (local probe
   page, throwaway Chrome), saves raw output, hunts for paths the tests miss. Fail → back to 4 (loop cap 3).
6. **Reviewer** (fresh agent) reads the diff: correctness, readability, deletions preferred, docs (`SKILL.md`,
   `README.md`) updated when behaviour changed. `blocking`/`should-fix` → coder fixes, verifier re-checks only those
   findings plus a regression run.
7. **Acceptance** only when the issue changes what an agent using the skill experiences on real sites, and only with
   the real-site budget: a naive agent that reads only `skills/browser/SKILL.md` runs a task from `ACCEPTANCE.md`.
8. **Report and PR.** Write `REPORT.md`, commit evidence with the change, push, open the PR: title, `Closes #N`,
   the report, and "Decisions made without you". Burn-down mode may merge it (below); otherwise never merge.

Tier scaling: *small* = coder (test first) → verifier → one reviewer. *standard* adds the test-writer.
*high* adds a design note in the issue/PR before code, reviewed by a fresh agent, and an acceptance run if a real
site is involved.

## Build mode (a new feature or tool)

Stages, each a fresh agent, each with its own evidence folder and ledger line:
0 intake (step 0, risks, unproven assumptions) → 1 spike for any assumption that would sink the design →
2 design (`DESIGN-*.md`: behaviour, module map, interfaces, task split; draft `ACCEPTANCE.md`) →
3 design review (≤3 rounds; council of three lenses — feasibility, fit, architecture via
`references/architecture-rubric.md` — when the tier is high) → 4 human design gate (skipped with `--hands-off`) →
5 tests first (red for the right reason, confirmed by you) → 6 coder ↔ verifier per task → 7 code review
(correctness; conformance and architecture; specialists when triggered) → 8 naive-agent acceptance (≤2 real-site
runs) → 9 outcome → 10 retro. Role briefs: `references/roles.md` (read its `.factory/<run>/` paths as `evidence/<run>/`).

## Burn-down mode

1. `gh issue list --state open --limit 100 --json number,title,labels,body`. Skip `needs-user` and `blocked` issues
   (they need the user's screen, login, approval or an external site). Order: bugs, then unproven items that are
   cheap to prove, then small enhancements, then large ones. Post the planned order to the user (step 0).
2. Run Issue mode for each, one PR per issue, until `--max` PRs (default 20) or the backlog is empty. Work issues one
   at a time on `main` unless two touch disjoint files — then they may run in parallel worktrees.
3. **Merge rule (burn-down only):** merge a PR (squash) once its gate is `pass` or `pass-with-fixes` with the fixes
   done, the full test suite is green on the rebased branch, and `REPORT.md` proves the change. This keeps later PRs
   from conflicting; the user reviews merged PRs at the end and can revert any. Anything that fails its cap is left
   open as a draft PR with the report, and the issue gets a comment saying why.
4. **New problems found along the way:** fix inline only if it is inside the current issue's scope and small
   (it would have been part of a correct fix anyway). Otherwise file a new issue (title, what you saw, evidence path,
   suggested fix, labels) and move on. New issues do not count against `--max` until they are worked.
5. End with a report: PRs merged / left open (links), issues filed, everything unproven, and every decision made
   without the user.

## Abandon

Stop fixing when acceptance failed twice, a `blocking` finding survives a loop cap, passing would mean weakening a
test or check, or the fix needs a different design. Leave the PR as a draft, write `POSTMORTEM.md` in the evidence
folder (earliest stage at fault, what its gate let through, the rule that would have stopped it), comment on the
issue, and move on (burn-down) or stop and tell the user.

## Learning

When a defect escaped a stage that should have caught it, write a one-sentence rule with the evidence file. Project
facts go to `AGENTS.md` / `SKILL.md` site notes; workflow rules are proposed as a diff to this skill — shown to the
user, never applied silently.

## Final message to the user

The outcome; what was built and where (PR links); what was proven, each with its evidence file; what is unproven or
`not-exercised`; issues filed; decisions you made without them; wall-clock time of the run.
