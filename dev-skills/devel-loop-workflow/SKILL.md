---
name: devel-loop-workflow
description: Run one autonomous development loop over this repo's GitHub issues - plan the backlog, burn it down through /devel-workflow with a capped multi-agent workflow, check the evidence, have workflow changes decided by an independent reviewer, update the ledger, and finish with a BMAD-style walkthrough artifact of what was built and why. Use when the user runs /devel-loop-workflow or asks to "run a loop", "burn down the issues" or "kick off the next loop".
argument-hint: "[--cap N] [--only #a,#b] [--skip #x] [--gated]"
disable-model-invocation: true
---

# devel-loop-workflow

One loop = plan → burn down (capped) → check → learn → walkthrough. Each issue inside the loop runs through
`/devel-workflow` (`dev-skills/devel-workflow/SKILL.md`): read that skill first; its rules (proceed by default,
severity, merge rule, who files issues, locked screen, real-site limits) apply here unchanged.

Request: $ARGUMENTS

Default cap: 30 issue attempts. Loop 5 (45 attempts, two browser lanes) ran 106 h with 307 agents; plan on 4
agent-hours per browser issue.

## 1. Say back the intent

Ten lines at most, then continue without waiting (`--gated`: wait): the cap, the planned order (step 2), the lanes,
what will be skipped and why (`needs-user`, `blocked`), and the expected duration. Save the frontmost app
(`lsappinfo info -only bundleid "$(lsappinfo front)"`): if the screen is locked, say the focus checks will be
`not-exercised` this loop — a warning, never a reason to wait.

Preflight, each a standalone command: `git -C <repo> status` (on `main`, clean, up to date), the unit suite green on
main, `gh auth status`, `.claude/settings.json` allowing the narrow `gh issue`/`gh pr` commands, and nothing listening
on the lanes' ports (`lsof -nP -iTCP -sTCP:LISTEN`, rows on 9335-9359, 8771-8799, 8871-8899; stop a leftover only when
its command line holds a path under `$TMPDIR` or the session scratchpad, otherwise tell the user).
Run `python3 dev-skills/devel-workflow/scripts/unlocked_run_debt.py` on main and start the message to the user with
the line it prints; exit 1 is a warning, never a reason to wait.
With `pstack`: `test -f <pstack>/skills/poteto-mode/worker.md`; the wrap-up records the pstack folder (its version) in the ledger.

## 2. Plan the backlog

`gh issue list --state open --limit 200 --json number,title,labels` and `gh pr list --state open --json
number,headRefName,isDraft,title`. Build the order from `/devel-workflow` Burn-down step 1:

- **prep** — issues that change lines every branch touches: run one at a time and merged before any lane starts
  (loop 6: #374)

0. **ready** — open PRs whose gates already pass (merge only; not counted against the cap); a PR whose merge with
   main conflicts in abx/tests or stealth-check/t_abx.py is a carry
1. **carry** — open PRs from the last loop, cheapest first, on their existing branch (≤2 more rounds)
   - **verify** — open PRs whose coder finished but no verifier ran: verifier → reviewer → gatekeeper, no coder
2. **high** — issues whose last attempt failed on design (`POSTMORTEM.md`, or rounds failing on different cases):
   reviewed negative-case design note before any code, else labelled `blocked`
3. **new** — bugs, then cheap unproven checks, then small enhancements, then large ones

Split into lanes: **lane A** takes anything touching browser behaviour; **lane B** takes unit-only and docs issues.
Lanes A and A2 may each run one `stealth-check/t_abx.py` at a time, on their own ports and scratch folder
(`ABX_IT_CDP_PORT`, `ABX_IT_WEB_PORT`, `ABX_IT_BASE`); lane B never runs it. Split lane-A items between lanes A and
A2 so items touching the same files stay in one lane; every item touching abx/abx/page.py or abx/abx/cli.py goes to
lane A. Size each lane by its expected hours (loop 5: lane A 106 h, A2 59 h, so A2 sat idle for 47 h). Lane A2
stays a trial through loop 6 (`evidence/INDEX.md` row L6-P1). Look up every PR's real branch name
(`gh pr view N --json headRefName`) rather than guessing it.

## 3. Run the burn-down

Run the Workflow tool with `scriptPath: ${CLAUDE_SKILL_DIR}/scripts/burn-down.js` and args:

```json
{ "cap": 30, "loop": 3,
  "ready": [{"n": 17, "pr": 44, "branch": "issue/17-pacing-check"}],
  "prep": [{"n": 374, "kind": "new", "labels": ["enhancement"]}],
  "laneA": [{"n": 81, "kind": "new", "labels": ["bug"]},
            {"n": 3, "kind": "carry", "pr": 37, "branch": "issue/3-snapshot-modal-first", "hint": "what is left", "labels": []},
            {"n": 1, "kind": "high", "pr": 35, "branch": "issue/1-settle-carousel", "related": [36], "labels": []}],
  "laneA2": [{"n": 90, "kind": "new", "labels": ["bug"]}],
  "laneB": [{"n": 78, "kind": "new", "labels": []}] }
```

Every lane item carries `labels`, copied from the step-2 `gh issue list` JSON, not typed from memory; the script
refuses to start without them and skips `needs-user`/`blocked` items without spending an agent (outcome `skipped-label`).

Optional `repo` and `worktrees` override the paths. Optional `pstack` (the plugin folder, e.g.
`~/.claude/plugins/cache/cursor-plugins/pstack/<version>`) runs every role as `pstack:poteto-agent` with its
principles (see `/devel-workflow` "Agents (pstack)"). Optional `scan` (`[{unit, files, lane}]`) turns on
self-repair: two scanners per unit (Opus, Fable) → one filer dedups, files `self-repair` issues and returns already-open issues the scanners rediscovered (no
duplicate; never ones labelled `needs-user`/`blocked`, with an open PR, or already attempted this run) → the lanes fix them
→ rescan main, up to `scanRounds` (default 4), until a round files nothing new or the cap is reached. The script runs: ready merges → prep items one at a time → lanes A, A2 and B in parallel (coder →
verifier loop → reviewer loop → gatekeeper per issue, the cap shared across lanes; `blocked` and `merge-refused`
don't count) → a wrap-up agent that files leftover issues, files one `needs-user` issue for PRs merged without
exercised focus checks, and appends the loop's rows to `evidence/INDEX.md` through a PR.

**Launch only from the loop request's own turn.** Every agent is briefed with the user message current at launch;
loop 2 was started in a turn whose message was an unrelated walkthrough edit, and 32 of 33 agents refused to merge or
file as "beyond the user's request" (5.2 h, nothing merged). If the launching turn carries another request, finish
that request first and ask the user to send the loop command on its own. The script also states the loop's authority
in every brief (`AUTH` in `burn-down.js`); keep it there.

While it runs, don't poll; you are notified when it ends. The user can pause it (stop the task) and you resume with
`resumeFromRunId` and the same args: finished agents are reused.

## 4. Check the results yourself

Before reporting, as the orchestrator:

- `git pull` on main; run the unit suite; record the count.
- Re-run `dev-skills/devel-workflow/scripts/gate.py` over every verdict of every merged issue
  (`evidence/issues/*/*/verdict.json`) and compare with what the gatekeepers claimed.
- Open at least one raw proof file for a sample of merged PRs (always for any PR touching launch, focus, input or
  pacing) and confirm it says what the report claims.
- File anything a gatekeeper could not file; list refused commands.

## 5. Learn: proposals decided independently

Write up to six proposals for changing the workflow, each with the evidence that motivated it (a stalled PR, a
cap hit, a refused command, a defect that escaped a stage). Give them to an independent reviewer — a fresh agent on a
different strong model (Fable at high effort), with the skills, the run results JSON and the evidence paths, not your
conclusions — which decides accept / accept-with-changes / deny with reasons and exact rule text. Record every
proposal and decision in the "Automated decisions" table of `evidence/INDEX.md`. Apply only accepted changes, in one
PR to the skills, and merge it.

## 6. Walkthrough (every loop)

Update the BMAD-style walkthrough artifact in place (same URL, recorded at the top of `evidence/INDEX.md`; template:
`references/walkthrough.html`). It is the user's main way to review the loop. Keep its shape:

- Header: what the product is, 4–5 stat tiles (lines of code, tests on main, PRs merged, hours unattended).
- **How it fits together**: architecture diagram and the user-facing loop — redraw if the architecture changed.
- **Epics → stories**: one card per feature or fix — the story ("As …, I …"), Why, Built, Proof (an evidence path),
  status chip. New epics for new capability; fold small fixes into a table.
- **This loop**: outcome bars (merged, merged with follow-up, refused, draft, abandoned, blocked, not reached) and a
  table of every issue with PR link, one line on what was built or why it stopped, and status.
- **Open and next**: needs-user items, unproven items, the next loop's plan.
- **How we made the loop** (bottom): the prompts that drove it (combined and cleaned), what changed in this loop's
  learning step, the loop diagram, and the cards for briefs/proof, records, and caps.

Every number on the page comes from a file or a `gh` call made in this step; no estimates presented as counts.
Republish with the Artifact tool (same file path or the artifact URL) and copy the page back to
`references/walkthrough.html`.

## 7. Report to the user

Short: walkthrough link; PRs merged / merged with follow-up / left open / abandoned / blocked; issues filed; what
is unproven or `not-exercised` (and the needs-user issue for an unlocked run); the automated decisions and whether
they were applied; refused commands; wall-clock time and agent count; the proposed next loop.
