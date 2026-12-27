---
name: devel-workflow
description: This project's build workflow. Restate the intent, then take a task, a GitHub issue, or the whole open-issue backlog through tests-first, coder and independent verifier, code review and acceptance, producing an evidence report that proves each change works, looping until it does. Use when the user runs /devel-workflow or asks to build, fix or burn down issues "with the workflow".
argument-hint: "<task in words | #<issue> | burn-down [--max N]> [--gated] [--tier small|standard|high]"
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

Then continue without waiting. Only with `--gated` do you stop here for the user's answer.

## Proceed, assess after, record

Hands-off is the default in every mode; `--gated` restores the step-0 question and the Build-mode design gate.
Do without asking: code, tests, docs, branches, worktrees, commits, plain pushes to `issue/*` branches (never a
force-push: bring a PR branch up to date with `git merge origin/main`, never a rebase), PRs, squash-merges to `main` under the merge rule,
filing and commenting on issues. Where you would have asked, take the conservative option and record it at once in
`DECISIONS.md` (what, why, evidence path, how to undo) and under "Decisions made without you" in the PR and the
final report.

Do not do, and do not wait for — label the issue `needs-user`, record the question, move on: a real website beyond
the acceptance budget or any new external site or service; credentials, logins, personal data; anything touching
the everyday Chrome or its profiles; deleting anything not re-derivable (unpushed work, evidence, the raw evidence
folder, the agent profile);
force-push or history rewrite on any pushed branch (on `main`, undo with a revert commit); changes to this skill, `gate.py` or
`.claude/settings*.json` (proposed as a diff in the ledger, applied only after an independent reviewer accepts it —
see "Learning").

A tool call refused by the permission system is not something to route around. Record the outcome as
`merge-refused` or `blocked-by-permission` with the exact command, leave the PR ready (not draft), comment on the
issue, continue. The final report lists these commands as one block.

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

- Python via `uv` only; never pip. Unit tests: `cd abx && uv run pytest -q -n 12`. A failure there is rerun
  without `-n`: the serial result decides, and a test that fails only in parallel becomes an issue. Integration:
  `uv run --project abx python stealth-check/t_abx.py` (throwaway Chrome on 9335 + local probe page on 8771).
  Lane A2 runs it on its own ports and scratch folder: `ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871
  ABX_IT_BASE=$TMPDIR/abx-it-a2`. One check alone: add `--only check_<name>` to the lane's command. Lane B never
  runs it.
- All iteration happens against the local probe (`stealth-check/`). A real website is used only in an acceptance
  run, at most 2 per task, never to "check something" mid-build. New external sites need the user's OK.
- Never touch the user's everyday Chrome or its profiles. The agent Chrome (`~/.agent-chrome`, port 9222) is for
  acceptance runs only; tests use throwaway profiles.
- Never book, buy, log in or enter personal data on a real site.
- Every CDP method abx uses must be on the allowlist in `abx/tests/test_allowlist.py`; adding one is a design
  decision the orchestrator records, with the tell it might create (`TELLS.md`).
- **A locked screen is a warning, never a stop.** At run start and before each integration run, save the frontmost
  app (`lsappinfo info -only bundleid "$(lsappinfo front)"`) to `screen-state.txt` in the round's evidence folder. If
  it is `com.apple.loginwindow`: write one warning line in the ledger, run everything anyway, and record the
  focus/frontmost checks as `not-exercised` with that file as the reason — never `pass`. Never wait, poll or retry
  for an unlock, and never hold a merge for it. `t_abx.py`'s lock-forced `FAIL … NOT EXERCISED: screen locked`
  lines, and the exit 1 they cause, count as not-exercised when they are the only FAILs. At the end of the run, file
  one `needs-user` issue naming main's SHA and every PR merged without its focus checks, marking those whose diff
  touches launch or focus code, so one unlocked `t_abx.py` run on main clears them all.
- Run `gh` commands as standalone calls (not chained after `cd … &&`), so the project's permission rules match.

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
    MANIFEST.tsv                   written by slim.py: the files it moved out of git or cut to an excerpt
```

**Raw files stay out of git.** Save raw output in the round folder, then run
`python3 ${CLAUDE_SKILL_DIR}/scripts/slim.py evidence/issues/<N>-<slug>` before every commit, and commit everything
it changed, `MANIFEST.tsv` included. It moves each round's subfolders and every file over 100 KB to the raw folder
(`<main checkout>-evidence/`, beside the main checkout and shared by every worktree), cuts a log over 60 lines to an
excerpt that keeps its FAIL, NOT-EXERCISED, focus-check and summary lines, and lists both kinds in `MANIFEST.tsv`.
A verdict cites the same path either way: `gate.py` counts a moved file while the raw folder holds it unchanged.
A cited file missing from its round folder is at `<main checkout>-evidence/<its path below evidence/>`; the issue's
`MANIFEST.tsv` lists it, and an excerpt's first line gives the full file's path. A reader on GitHub sees only what
is committed, so quote the lines that prove a claim in `REPORT.md`. Never delete from the raw folder.

`REPORT.md` is for the user and for you: what changed, then a `| check | result | evidence file |` table where
every row links a raw file, then what is unproven or `not-exercised`. It is a committed evidence file; the PR description is a
summary of at most 40 lines (Why / What changed / Scope / Tradeoffs / Blast Radius / Verification) that links it. Generate the tables with `python3 ${CLAUDE_SKILL_DIR}/scripts/report.py
evidence/issues/<N>-<slug>` and write the prose above them; write it with a shell redirect if the file-writing tool
refuses. No `REPORT.md`, no merge.

## Gates

Each agent writes `verdict.json` (`references/verdict.schema.json`). Findings are `blocking`, `should-fix` or `nit`;
checks are `pass`, `fail` or `not-exercised`. Derive the gate with
`python3 ${CLAUDE_SKILL_DIR}/scripts/gate.py <verdict.json>` (0 pass · 10 pass-with-fixes · 20 fail · 2 invalid — a
claim without evidence is invalid). Before advancing, open at least one raw file the verdict cites and confirm it
says what the verdict claims; write the ledger line.

**Severity.** `blocking` is any of: (a) main does better than the branch on the same reproduction (save both runs);
(b) abx reports success for something that did not happen or happened to a different element; (c) the issue's own
Done-when proof fails; (d) a new automation tell or a CDP method off the allowlist; (e) a test line removed or
changed after the tests commit with no ruling in `DECISIONS.md`. Anything else worth changing is `should-fix`.
When a PR's only blocking finding is one (a) finding that falls under no other class, it is `should-fix` if both
runs of its reproduction, on the commit being merged, show: the same exit code, `url=`, value in every field of the
page, and pressed element (or none in both runs); no false line in the branch's stdout or stderr; no input event
reaching the page from the branch beyond those from main; and the branch at most 10 s slower. Save both runs and
quote each compared line from both, with its path, in `DECISIONS.md`. The gatekeeper opens both runs before merging.
A PR gets this once.
A defect's reproduction is the finding's `evidence`, not a `check`. `checks` are only what must hold for any merge:
unit suite, integration run, tests-untouched diff, the issue's proof, the main-vs-branch regression run.

**Test changes are ruled in the round they happen.** A tests diff with only added lines needs no ruling. Any removed
or changed test line is ruled by that round's verifier (never the coder) in `DECISIONS.md`. Still unruled at the
gatekeeper means `blocking`. Once `origin/main` has been merged into the branch, the tests-untouched diff is
`git log -p --first-parent --no-merges <tests-commit>..HEAD -- abx/tests stealth-check/t_abx.py` (the branch's own
commits) plus `git show --remerge-diff <merge-commit> -- abx/tests stealth-check/t_abx.py` for each merge (the conflict
resolution). Test lines main changed are not this PR's changes; a removed or changed test line in a conflict
resolution is ruled like any other.

**Integration flakes.** Save `sysctl -n vm.loadavg` beside `screen-state.txt` for each integration run. Repeat a FAIL
that the diff does not explain 3 times, each with the integration command plus `--only check_<name>` for the check
that failed; a check with an open flake issue gets the repeats too.
0 of 3 failing is a flake, not a finding: comment on the check's open flake issue with the lane and load average, or
return a proposed issue `t_abx.py flake: <check>` when it has none. Otherwise it is a finding.

**Merge rule.** Squash-merge when all hold: (1) no open `blocking` finding and no failed check in the last verifier
and last reviewer verdicts; (2) a reviewer has read the final diff — if the verify loop reached its cap with only
`should-fix` open, run one reviewer round before deciding; (3) the full unit suite is green on the branch after `git merge origin/main` (conflicts resolved keeping both
intents; non-trivial conflict → left open),
run locally on macOS, saved as `rebased-tests.txt` (this local run is the only test gate; GitHub Actions runs only when started by hand);
(4) `REPORT.md` exists and its table proves the Done-when; (5) after `git merge origin/main`, `slim.py --check` on
every `evidence/issues/` folder the PR changes exits 0. Before a loop cap, `should-fix` goes to a fix wave. A PR gets at most two reviewer rounds; a `should-fix` the second one leaves is at the cap. At the cap, open `should-fix`, `nit` and `not-exercised`
items do not stop the merge. Nits go under "Nits" in `REPORT.md` and into no issue. When a `should-fix` item is open,
or a `not-exercised` item other than the focus checks a locked screen forces, first file ONE follow-up issue
(`Follow-up to #N: …`; each such finding's id, claim, evidence path, suggested fix), cite its number under "Deferred"
in `REPORT.md` and the PR body, and record the deferral in `DECISIONS.md`. A `blocking` finding at the cap → draft PR,
`POSTMORTEM.md`, issue comment (Abandon).

## Issue mode (one issue → one PR)

1. **Read** the issue and the code it touches. Step 0 to the user; save it as `INTENT.md`. Pick the tier:
   *small* (one module, easy to undo — most issues), *standard*, *high* (a new CDP method, input/stealth behaviour,
   persisted state, anything on a real site).
2. **Branch** `issue/<N>-<slug>` from an up-to-date `main`.
3. **Tests first** (standard/high: a separate test-writer agent; small: the coder writes the failing test first and
   saves the red run). Commit the tests; that commit is the baseline.
4. **Coder** implements. You then run, and save: the full unit suite, the integration test when the change touches
   browser behaviour, and `git diff <tests-commit> -- abx/tests stealth-check/t_abx.py` (see the test-change rule
   under Gates).
5. **Verifier** (fresh agent) tries to break it and produces the **proof**: exercises the real behaviour (local probe
   page, throwaway Chrome), saves raw output. Round 1 hunts for paths the tests miss. Rounds 2 and later check only
   the given findings, a regression run and the fix wave's own diff; a new `should-fix` goes on the follow-up list
   and a new `nit` stays in the verdict; neither fails the round. Fail → back to 4 (loop cap 3).
6. **Reviewer** (fresh agent) reads the diff: correctness, readability, deletions preferred, docs (`SKILL.md`,
   `README.md`) updated when behaviour changed, prose written per `dev-skills/crisp-writing/SKILL.md`. `blocking`/`should-fix` → coder fixes, verifier re-checks only those
   findings plus a regression run.
7. **Acceptance** only when the issue changes what an agent using the skill experiences on real sites, and only with
   the real-site budget: a naive agent that reads only `skills/browser/SKILL.md` runs a task from `ACCEPTANCE.md`.
8. **Report, PR, merge.** Write `REPORT.md`, run `slim.py`, commit evidence with the change, push, open the PR: title,
   `Closes #N`, the report, and "Decisions made without you". Write the report and PR text per
   `dev-skills/crisp-writing/SKILL.md` (add no facts). Merge under the merge rule (Gates); the user reviews
   merged PRs afterwards and can revert any.

Tier scaling: *small* = coder (test first) → verifier → one reviewer. *standard* adds the test-writer.
*high* adds a design note in the issue/PR before code, reviewed by a fresh agent, and an acceptance run if a real
site is involved.

## Build mode (a new feature or tool)

Stages, each a fresh agent, each with its own evidence folder and ledger line:
0 intake (step 0, risks, unproven assumptions) → 1 spike for any assumption that would sink the design →
2 design (`DESIGN-*.md`: behaviour, module map, interfaces, task split; draft `ACCEPTANCE.md`) →
3 design review (≤3 rounds; council of three lenses — feasibility, fit, architecture via
`references/architecture-rubric.md` — when the tier is high) → 4 human design gate (only with `--gated`) →
5 tests first (red for the right reason, confirmed by you) → 6 coder ↔ verifier per task → 7 code review
(correctness; conformance and architecture; specialists when triggered) → 8 naive-agent acceptance (≤2 real-site
runs) → 9 outcome → 10 retro. Role briefs: `references/roles.md` (read its `.factory/<run>/` paths as `evidence/<run>/`).

## Burn-down mode

1. `gh issue list --state open --limit 100 --json number,title,labels,body`. Skip `needs-user` and `blocked` issues
   (they need the user's screen, login, approval or an external site). Order: (0) open PRs that already pass —
   merge `origin/main` into the branch, local unit suite, plain push, squash-merge; (1) open PRs from the last loop on their existing branch, cheapest first: one
   fresh-coder round on the open findings, the narrowed re-verify, one reviewer round, then the merge rule — at most
   2 more rounds, not a fresh 3; (2) issues whose last attempt failed on design (a `POSTMORTEM.md` or three rounds
   failing on different cases) only as tier *high* with a reviewed negative-case design note before code, otherwise
   label them `blocked`; an issue whose design note is rejected a second time also gets `needs-user`, with the reviewer's open question quoted in the issue comment; (3) the backlog: bugs, then unproven items that are cheap to prove, then small enhancements,
   then large ones. Post the planned order to the user (step 0).
2. Run Issue mode for each, one PR per issue, until `--max` issue attempts (default 20, carry-overs included;
   `merge-refused` and `blocked` outcomes don't count) or the backlog is empty. Work issues one at a time on `main`
   unless two touch disjoint files — then they may run in parallel worktrees. Lanes A and A2 may each run one
   `stealth-check/t_abx.py` at a time, on their own ports and scratch folder (`ABX_IT_CDP_PORT`, `ABX_IT_WEB_PORT`,
   `ABX_IT_BASE`); lane B never runs it.
3. Merging follows the merge rule under Gates; it keeps later PRs from conflicting.
4. **New problems found along the way:** fix inline only if it is inside the current issue's scope and small
   (it would have been part of a correct fix anyway). Otherwise it becomes a new issue (title, what you saw, evidence
   path, suggested fix, labels). New issues do not count against `--max` until they are worked.
   **Who files.** Coder, verifier and reviewer return proposed issues; they do not file. The gatekeeper — the last
   agent on the issue, holding every proposal and the final state — files them after a
   `gh issue list --state all --limit 200` dedup, drops any made stale by later rounds, and may file issues of its own
   for deferred findings. Exception: when a finding can only be closed by an issue number (a tracker the PR must
   cite), the agent that owns the fix files it at once, after the same dedup search. If filing is refused, return the
   full issue text in the output (never only a scratchpad path); the orchestrator files those before the final report.
5. End with a report: PRs merged / left open (links), issues filed, everything unproven, and every decision made
   without the user.

## Abandon

Stop fixing when acceptance failed twice, a `blocking` finding survives a loop cap, passing would mean weakening a
test or check, or the fix needs a different design. Leave the PR as a draft, write `POSTMORTEM.md` in the evidence
folder (earliest stage at fault, what its gate let through, the rule that would have stopped it), comment on the
issue, and move on (burn-down) or stop and tell the user.

## Learning

When a defect escaped a stage that should have caught it, write a one-sentence rule with the evidence file. Project
facts go to `AGENTS.md` / `SKILL.md` site notes; workflow rules are proposed as a diff to this skill.
An independent reviewer (a fresh agent on a different, strong model, e.g. Fable at high effort, given the skill,
the run results and the evidence — not your conclusion) decides each proposal: accept, accept-with-changes or deny,
with the reason and evidence. Apply only what it accepts. Record every proposal and decision in the "Automated
decisions" table of `evidence/INDEX.md` (the progress board) so the user can review them later.

## Final message to the user

The outcome; what was built and where (PR links); what was proven, each with its evidence file; what is unproven or
`not-exercised`; issues filed; decisions you made without them; wall-clock time of the run.

## Agents (pstack)

When the pstack plugin is installed, every role runs as `pstack:poteto-agent`: its kickoff starts with
`Read <pstack>/skills/poteto-mode/worker.md before anything else.`, names the principle leaves for its role
(coder: laziness protocol, subtract before you add, fix root causes, test behaviour not implementation, no-comments
before review, plus the matching poteto-mode playbook; reviewer: minimize reader load, test behaviour not
implementation, as lenses only, no edits or spawns; verifier: prove it works, explain the number), and states where this workflow overrides worker.md: the review rounds
and gates here are the bar (Severity decides blocking, including tells and unruled test changes; should-fix still
gets fix waves), a blocking finding turns the PR back to draft, and evidence stays under `evidence/`.
`/devel-loop-workflow` does this when launched with `args.pstack` (see its step 3). Without pstack, roles run as
plain agents with the same briefs.

