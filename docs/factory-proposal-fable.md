# Factory shape review and proposal (independent reviewer, 2026-12-13)

Read-only review. Nothing in the repo, on GitHub or in settings was changed. Sources: the two skills,
`burn-down.js`, `evidence/INDEX.md`, the workflow run records under
`~/.claude/projects/-Users-dphang-dev-agent-browser/cafcf137-…/workflows/wf_*.json` and their `journal.jsonl`,
live `gh` reads, `claude --help` (v2.1.337), the Workflow authoring reference, and the Claude Code docs
(via a docs sub-agent; quotes are close to verbatim, not character-checked). Section 7 lists what is confirmed
and what is not.

## 0. Answer in five lines

1. The inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate,
   independent learning reviewer) is right and is the part that produced the 40 merges. Keep it.
2. The outer shape is wrong: one long conversation is the only holder of loop state, and one Workflow call is
   the unit of a whole loop with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**: an orchestrator session lives for one batch, boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Resume stays as a same-session
   optimisation only.
5. The biggest throughput fact nobody has acted on: in loop 4, lane A ran 307 agents for 101.2 agent-hours and
   lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That is why the
   run was long enough to meet a weekly limit.

## 1. Verdict on the current shape

### What I measured (loop 4, run `wf_4958e083-a5c`)

| fact | value | source |
|---|---|---|
| wall clock / agents / tokens | 103.2 h / 400 / 65.1 M | run record `durationMs`, `agentCount`, `totalTokens` |
| outcomes | 39 merged, 12 left-open, 1 blocked, 1 merge-refused (a 40th, PR #204, merged on a second attempt) | run record `result`; `gh pr view 204` |
| per issue | median 1.85 h wall, 7 agents; max 6.9 h | `workflowProgress` |
| where the time went | verify 34.4 h, first coder 27.6 h, fix waves 28.4 h, scan 10.6 h, review 6.3 h, gatekeeper 3.0 h | same |
| lane use | A: 307 agents, 101.2 h. B: 39 agents, 3.2 h, last one ended at hour 5.3 | same |
| end of run | `[file r3] failed: You've hit your weekly limit`, then `scan round 3: nothing new to file; stopping`, then `[wrap-up] failed`. Run `status` is still `"completed"`, `wrap` is `null` | run record `logs`, `status` |
| result size handed back to the orchestrator | 158 KB of JSON (loop 3: 75 KB) | `len(json(result))` |
| ledger | `evidence/INDEX.md` has no loop 4 section | file |
| backlog | 136 issues created since loop 4 started, 97 still open; 141 open in total | `gh issue list` |
| leftovers on disk | 21 issue worktrees, 13 open PRs (7 draft) | `git worktree list`, `gh pr list` |

The skill's planning number ("~25 min per issue") is off by about 4x for loop 4.

### Load-bearing, keep as is

- The per-issue pipeline with separate fresh agents, `verdict.json` per round, `gate.py`, the Severity definition
  and the merge rule. Of loop 4's 12 left-open results, 5 were correct refusals on a blocking finding (#165, #171,
  #179, #181, #273), 2 were the carried ready PRs (#44 on a non-mechanical merge conflict, #91), and 5 were bug B1.
- GitHub issues and PRs as the work queue; `needs-user` / `blocked` labels skipped mechanically (L3-P3).
- "Who files" (gatekeeper after dedup) and "permission refusals are recorded, not routed around".
- `AUTH` in every brief, and launching from the loop's own turn.
- One worktree per issue; `git merge origin/main`, never rebase or force-push.
- The learning step decided by an independent reviewer, recorded in "Automated decisions".
- The walkthrough artifact as the owner's review surface.

### Fragile because of the shape

| # | failure seen | why the shape causes it |
|---|---|---|
| S1 | Pending decisions (the #193 ruling, which PRs to merge, items for the owner) lived in the conversation and a `/private/tmp` scratchpad; compaction turned them into a summary | The orchestrator is a long-lived conversation and is the system of record for loop-level state. Principle 4 ("state lives in files") was applied to issues but never to the orchestrator itself |
| S2 | Wrap-up never ran, so loop 4 has no ledger rows, no follow-up issues, no unlocked-run issue | All bookkeeping is one agent at the very end of a 103 h call. Any abnormal end loses all of it. Bookkeeping must be written per issue as it finishes |
| S3 | A dead session cannot continue the run | Docs: workflows are "resumable in the same session"; "in a fresh session, Claude has no earlier run to relaunch". The plan (lane lists, scan-filed items, attempts used) exists only in script memory and the launching turn |
| S4 | 103 h unobserved; step 4 checks happen once, after everything | Loop 2 burned 5.2 h with 26 of 33 outcomes `blocked` before anyone looked. A loop-sized call has no checkpoint where a cheap check can stop a systematic failure |
| S5 | The result of the call (158 KB) lands in the orchestrator's context | The return value is the transport for per-issue detail, so the bigger the loop, the closer the orchestrator is pushed to compaction at the moment it has to do its checks |
| S6 | 101 of 103 hours were one serial lane | "Lane A owns `t_abx.py`" holds a lock for the whole issue (hours) to protect an integration run (minutes). `CDP_PORT = 9335` is hard-coded in `stealth-check/t_abx.py:44`; `WEB_PORT` is already env-overridable |
| S7 | Scan findings and transcripts cited from the session scratchpad (`/private/tmp/…/scratchpad/live/f1-b.txt` appears as evidence in round-3 scanner output) | Scanners have no evidence folder, so their proof lands where the OS can wipe it. The 16 round-3 scanner results exist only in the session journal |
| S8 | 136 issues created against 40 merged | The scan → file → fix loop generates work faster than it lands, and nothing in the loop asks whether the backlog is the right backlog. This is a product-direction gap, not a crash issue, but the shape hides it |

### Incidental bugs (fix, but they do not argue for a new shape)

| # | bug | evidence | fix |
|---|---|---|---|
| B1 | `capped` is computed before the reviewer loop (`burn-down.js:127`), so a reviewer loop that ends at round 2 with `should-fix` reports `capped=false` | #175, #189, #146, #180, #235 all ended verify `pass`, review `pass-with-fixes`, left open; #189's gatekeeper wrote "the loop cap has not been reached" | set capped when either loop exhausts its rounds |
| B2 | A null filer is read as "nothing new" (`:311-313`); a null scanner as "found nothing"; a null gatekeeper as `outcome: 'unknown'` and the lane carries on | loop 4 log lines above | section 4 |
| B3 | Run `status: "completed"` after two agents died on the limit | run record | never read `status` as "the loop finished"; trust per-issue outcomes |
| B4 | Positional `ALL_CHECKS[n]` indices in `t_abx.py` collide across concurrent PRs (twice) | PR #44 gatekeeper: "ALL_CHECKS[43] and [44] now belong to main's checks" | product issue: key checks by name, not index. Until then, a second parallel lane only makes this worse |
| B5 | Force-push refusals | Docs: auto mode blocks "Force push" by default, so this was the documented default, not classifier noise; already fixed by L3-P1 | none |
| B6 | `gh pr merge` refused 3 of 12 times in loop 1, once in loop 4 (#279 / PR #302) | INDEX P2; run record | keep `merge-refused` → `ready` path; it works |
| B7 | CI cost | resolved (#320) | none |

### Delete

- The wrap-up agent (replace with a script that reads per-issue outcome files; section 2).
- The `ready` phase's hard-coded "passed every gate in loop 1" prompt; it becomes one `kind` of the same per-issue
  function.
- Step 3's "you resume with `resumeFromRunId`" as the recovery story.
- The idea of a loop-sized Workflow call, and with it the 30/50 cap as a single-call parameter (the cap becomes a
  loop budget spent across batches).
- The "~25 min per issue" planning number.

## 2. Target design

### Roles and lifetimes

| role | what it is | lifetime | holds state? |
|---|---|---|---|
| Owner | the one human | permanent | sets direction through issues and labels; answers `needs-user`; reads the walkthrough |
| Runner | whatever starts a shift: the owner typing `/factory` in a new session, later a ten-line shell loop calling `claude -p "/factory"` | none | no. It contains no judgement |
| Shift orchestrator (PM) | one Claude Code session running the `/factory` skill | **one phase step or one batch**, then it writes a handoff and stops. Target: never reaches compaction | no. Everything it knows it read at boot or wrote to the ledger |
| Batch | one Workflow call running `burn-down.js` over at most `batch` issue attempts | 8 attempts (section 4) | only in flight; per-issue results are durable before the call returns |
| Issue owner | `runIssue()` in the script plus the gatekeeper agent, exactly as today | one issue attempt | writes `outcome.json` to the issue's evidence folder on its branch |
| Workers, verifiers, reviewers | unchanged | one round | `verdict.json` + raw files, pushed each round (already true) |
| Learning reviewer | unchanged, a fresh agent on a different model | one retro step | decision table in `evidence/INDEX.md` |

On "we moved from single task to multiple task owning": the session went from owning one build to owning a
portfolio (several loops, a walkthrough, a learning backlog, owner decisions). A portfolio cannot live in a
context window. The next step of the team / owner / iteration pattern is not a bigger or smarter PM; it is a PM
whose memory is entirely external, so any session can be the PM for a few hours.

I would not add long-lived per-issue owner agents. The script already is the deterministic per-issue owner, and
an issue's state fits in files.

### Where every piece of state lives

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

| state | home | written by | read by |
|---|---|---|---|
| Work items, their status | GitHub issue open/closed + labels (`needs-user`, `blocked`, `self-repair`) | filer, gatekeeper | planner |
| Attempt in progress | PR (draft/ready/merged) + branch `issue/<N>-<slug>` | coder, gatekeeper | planner |
| Per-round proof | `evidence/issues/<N>-<slug>/r*/verdict.json` + raw files, committed on the branch | each agent (today) | gatekeeper, planner |
| **Per-issue outcome (new)** | `evidence/issues/<N>-<slug>/outcome.json`, committed and pushed on the branch before any merge attempt; reaches main through the squash | gatekeeper | planner, `ledger.py`, walkthrough |
| **Loop record (new)** | one GitHub issue per loop, label `factory-run`, title `Factory loop 5`. Body = the loop's parameters. Comments = an append-only event log. Open = loop in progress; closed = loop finished | shift orchestrator | every boot |
| Questions for the owner | `needs-user` issues (today), each linked from the loop record | gatekeeper, orchestrator | owner |
| Rulings the orchestrator owes (e.g. the #193 test ruling) | a comment on that PR, plus an entry in the handoff event's `open_decisions` | orchestrator | next shift |
| Ledger rows | `evidence/INDEX.md`, **generated** by `ledger.py` from `outcome.json` files; idempotent, re-runnable by anyone | script, merged by PR | owner |
| Workflow decisions | "Automated decisions" table (today) | retro shift | owner |
| Exclusive-orchestrator lock | `~/.abx-factory/lock` (pid, session id, start time). Local on purpose: it guards this machine's ports and worktrees | boot | boot |
| Worktrees, workflow journals, scratchpad | local disk, **cache only** | agents | same-session resume |
| Pointer for a cold session | three lines in `AGENTS.md` (loaded at session start, and per the docs the project instruction file is re-read after compaction) | once | every session |

Why a GitHub issue for the loop record rather than a file in the repo: a file on `main` needs a PR per update
and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk
is what just failed. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list,
the log is append-only so there is nothing to merge, and the owner can read it from a phone. Alternative if you
prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second
worktree and buys little.

### Schemas

Loop record body (fenced JSON; set once, edited only by the owner or a recorded decision):

```json
{"schema": 1, "loop": 5, "cap": 30, "batch": 8, "pstack": "<folder or null>",
 "scan": [{"unit": "page.py", "files": ["abx/abx/page.py"], "lane": "A"}], "scan_rounds": 4,
 "only": [], "skip": [], "main_at_open": "d2ab1877", "tests_at_open": 769,
 "phase_order": ["plan", "burn", "check", "learn", "walkthrough", "report"]}
```

Loop record comments, one fenced JSON object each, `kind` one of:

```json
{"kind": "shift-start", "session": "<id>", "pid": 123, "at": "<date -u>", "phase": "burn"}
{"kind": "batch-launched", "run_id": "wf_…", "session": "<id>", "items": [{"n": 273, "kind": "carry", "lane": "A"}]}
{"kind": "batch-result", "run_id": "wf_…", "status": "ok | interrupted | crashed",
 "reason": "weekly limit, resets <time> | null agents | …", "attempts": 6, "agents": 52, "tokens": 8100000,
 "wall_h": 11.4, "issues": [{"n": 273, "pr": 291, "outcome": "merged"}]}
{"kind": "phase-done", "phase": "check", "artefact": "<path or URL>"}
{"kind": "handoff", "phase": "burn", "attempts_used": 14, "next": "one more batch, then check",
 "not_before": "<time or null>", "open_decisions": [{"what": "rule test change in PR #193", "where": "<PR comment URL>"}],
 "refused_commands": [], "notes": "≤10 lines for a cold reader"}
```

Derived on every boot, never stored: the queue, each issue's `kind`, attempts used (sum of `batch-result`
events, one per `run_id`), the current phase (last `phase-done` or `handoff`).

`outcome.json` (per issue, per attempt; the gatekeeper's existing structured output plus four fields):

```json
{"schema": 1, "issue": 175, "pr": 193, "loop": 4, "run_id": "wf_…", "head_sha": "36abbb9",
 "outcome": "merged | merged-with-followup | merge-refused | left-open | abandoned | blocked | interrupted",
 "next": "none | merge | fix-wave | review | redesign | owner",
 "rounds": {"verify": 2, "review": 2}, "capped": true,
 "open_findings": [{"id": "RR1", "severity": "should-fix", "claim": "…", "evidence": "<path>"}],
 "followup_issue": null, "focus_exercised": false, "touches_focus_or_launch": false,
 "spot_check": "…", "refused_commands": [], "filed_issues": [], "unfiled_issues": []}
```

### The planner (mechanical, `factory.py plan`)

It maps durable state to the `kind` vocabulary the script already has. This table is the whole recovery story:

| what GitHub and the branch show | kind | what runs |
|---|---|---|
| open issue, label `needs-user` or `blocked` | skip | nothing |
| open issue, no PR, no branch | `new` | full pipeline |
| branch exists, no PR | `new` on the existing branch | coder continues, opens the PR |
| PR open; `outcome.json` at head says `merge-refused`, or `next: merge` | `ready` | gatekeeper only; not counted |
| PR open; `outcome.next` is `fix-wave` | `carry` | fresh coder, ≤2 rounds |
| PR open; `outcome.next` is `review` | `verify` | reviewer → gatekeeper |
| PR open; **no `outcome.json`, or its `head_sha` is not the branch head** (an interrupted attempt) | `verify` if a coder verdict exists at head, else `carry` | resumes at stage granularity |
| PR draft with `POSTMORTEM.md`, or `outcome.next` is `redesign` | `high` | design note first, else `blocked` |
| PR merged, issue closed | done | `ledger.py` picks it up |

### Idempotency rules

| step | rule that makes a second run harmless |
|---|---|
| open a loop | refuse if an open `factory-run` issue exists |
| boot | take the local lock; if the lock's pid is alive, stop and say so |
| plan | pure function of GitHub + branches; no writes |
| launch batch | write `batch-launched` right after the Workflow call returns its run id; a `batch-launched` with no `batch-result` is an orphan the next boot must close first |
| create worktree / branch / PR | check first (`git worktree list`, `gh pr list --head <branch>`); reuse if present. Today's coder brief already says "if it doesn't exist" for the worktree; add the same for the PR |
| evidence round | folder names carry round and role; a re-run writes the next free round, never overwrites |
| merge | `gh pr view --json state` first; already merged → record and clean up |
| file an issue | dedup search first (today's rule); the follow-up title `Follow-up to #N: …` is the key |
| `outcome.json` | commit and push **before** `gh pr merge`, so a merge that succeeds and a session that then dies still leaves a true record |
| ledger | `ledger.py` regenerates the loop's section from `outcome.json` files; running it twice gives the same file |
| `batch-result` | keyed by `run_id`; a boot that finds one already posted does not post another |
| remove a worktree | only after `git -C <wt> status --porcelain` is empty and `git log @{u}..` is empty; otherwise leave it and list it in the handoff (loop 3 left an unpushed rebase in `issue-8`) |
| walkthrough | same artifact URL (top of `INDEX.md`); every number recomputed from files |

## 3. Boot and handoff protocol

### What a boot does

1. Lock. Read the pointer in `AGENTS.md`, then the open `factory-run` issue (body + all comments).
2. Reconcile, in this order:
   a. Orphan batch (a `batch-launched` with no `batch-result`): look for
      `~/.claude/projects/<project>/<session>/workflows/<run_id>.json`. If found, take `logs`, `agentCount`,
      `totalTokens`, and per-issue outcomes from it; grep the logs for `hit your .* limit` and `resets`. If not
      found, status is `crashed`. Either way post the `batch-result`, with per-issue outcomes taken from GitHub
      and `outcome.json`, not from the run record alone.
   b. `factory.py status`: main's SHA and clean tree, open PRs, worktrees with unpushed work, issues by label.
   c. Compare with the last `handoff`. Where they differ, GitHub wins and the difference goes in this shift's notes.
3. Decide the one thing this shift does, from the phase and budget (below). Say it back in ten lines.
4. Do it. Post `phase-done` or `batch-result`.
5. Post `handoff`. Release the lock. Stop.

### What an outgoing session writes

The `handoff` event, always, as its last act, and nothing else is owed. Because every earlier step wrote its own
event, a session that dies without a handoff costs the next boot one reconcile pass, not information. That is
the test of the design: **the handoff is a convenience, not a dependency.**

### Draft skill: `dev-skills/factory/SKILL.md`

```markdown
---
name: factory
description: Boot as this repo's factory orchestrator for one shift - read the loop record, reconcile it against GitHub, do one batch or one loop step, write a handoff and stop. Use when the user runs /factory, or asks to "continue the loop", "pick up the factory" or "start the next loop".
argument-hint: "[status | new-loop --cap N [--batch N] | shift]"
disable-model-invocation: true
---

# factory

You are the orchestrator for one shift. You have no memory of earlier shifts and need none: the record is
GitHub and the repo. Do not rely on anything in this conversation that is not also in the record. Rules of
`/devel-workflow` apply unchanged (proceed by default, severity, merge rule, who files, refusals recorded).

Request: $ARGUMENTS   (default: shift)

## 1. Boot
- `python3 ${CLAUDE_SKILL_DIR}/scripts/factory.py lock` - if another orchestrator is alive, say so and stop.
- `gh issue list --label factory-run --state open --json number,title` - none: with `new-loop`, create one
  (body per references/loop-record.md) and continue; otherwise report "no loop open" and stop.
- `gh issue view <n> --comments` - read the body and every event.

## 2. Reconcile (GitHub wins over any note)
- A `batch-launched` with no `batch-result`: `factory.py close-orphan <run_id>` and post what it prints.
- `factory.py status` - main, open PRs, worktrees with unpushed work, label counts, attempts used.
- List every difference from the last `handoff` in your notes.
With `status`: print this and stop here.

## 3. One step, chosen by phase
- **burn**: if attempts used < cap and `factory.py plan --batch <batch>` is non-empty and `not_before` has
  passed: post `shift-start`, run the Workflow tool with `burn-down.js` and the planner's JSON as args, post
  `batch-launched` with the run id. When it returns, post `batch-result` (status from the script's own
  `status` field and null counts, never from the tool's "completed"). If two batches in a row are
  `interrupted`, or the first three issues of a batch all end `blocked`, do not launch another: hand off.
  Otherwise the phase is done: post `phase-done`.
- **check**: `/devel-loop-workflow` step 4, then `ledger.py` → PR → merge.
- **learn**: step 5 (independent reviewer decides). **walkthrough**: step 6. **report**: step 7, then close
  the loop issue.
One step per shift. Do not start a second.

## 4. Hand off (always, even after a failure)
Post a `handoff` event: phase, attempts used, what the next shift should do, `not_before` if a usage limit
was hit, every decision you owe with a link to where it is recorded, refused commands, ≤10 lines of notes
for a reader with no context. `factory.py unlock`. Tell the user the same in five lines and stop.
```

Supporting three lines for `AGENTS.md`:

```markdown
Factory: loop state is the open GitHub issue labelled `factory-run` plus `evidence/issues/*/outcome.json`.
To act as orchestrator run `/factory` (one shift, then it hands off). Never keep loop state only in a
conversation or a temp folder.
```

### Safety net for sessions that do get compacted

A `SessionStart` hook with matchers `startup|resume|compact` that runs `factory.py status --brief`. Docs: for
SessionStart "Claude Code adds plain-text stdout as context", and SessionStart hooks matching `compact` run
again after compaction. This is the cheap fix for the exact symptom reported (a summary replacing pending
decisions): after compaction the session is handed the record again. I would use this rather than PreCompact:
PreCompact stdout only steers the summary, and a summary is what failed.

## 4. Chunking and usage limits

### Batch size

One batch = **8 issue attempts** (planner-chosen, across lanes). Reasons, in order of weight:

- It bounds unobserved time to roughly 8–15 h at loop 4's 1.85 h median, so a loop-2 style systematic failure
  costs one batch, and the orchestrator's checks run 4–6 times per loop instead of once.
- It keeps the returned result small. Have the script return `{status, attempts, issues: [{n, pr, outcome}]}`
  only; detail is in `outcome.json`. Loop 4's 158 KB becomes about 1 KB.
- A crash loses at most the in-flight issues, and those resume at stage granularity through the planner.
- Scripts cannot read the clock (`Date.now()` throws in Workflow scripts), so a batch has to be bounded by
  count, not hours.

Not smaller than about 5: each shift pays a boot, a reconcile and a unit run on main. Not "one issue per
Workflow call": that moves the loop logic into the model, which is what the script exists to prevent.

A loop is then: plan → batches until the cap or an empty plan → check → learn → walkthrough → report, each a
shift. Scan rounds become "one scan + file step" at the start of a batch when the planner's queue is short,
with scanner output written to `evidence/scans/loop<N>-r<k>/` so it survives (S7).

### Same-session resume

Keep it as an optimisation: if the session that launched a batch is still alive when the batch stops, relaunch
with `resumeFromRunId` and the same args. Never plan around it. Docs: "Resumable in the same session"; after
`claude --resume <session>` a relaunch can work; "in a fresh session, Claude has no earlier run to relaunch".

### Usage limits: detect, record, never misread

In the script (about 25 lines):

- `agent()` returns null for a user skip **or** a terminal API error; the script cannot tell which and cannot
  see the error text. So: any null from a required role marks that issue `interrupted` (not `unknown`, not
  "nothing found"), and **two consecutive nulls set `halted = true`**: no new issue starts, no scan round
  starts, the script returns `{status: "interrupted", nulls: [labels…]}`.
- Filer null → `interrupted`, and the findings are returned so the orchestrator can post them, instead of
  "nothing new to file; stopping".
- Scanner null stays tolerated but counted (today's `scanFailures`), and a round where more than half the
  scanners are null is `interrupted`.
- No wrap-up agent exists to lose. `interrupted` does not count against the cap (same treatment as
  `merge-refused`).

In the orchestrator:

- The reason text is in the run record's `logs` (`[file r3] failed: You've hit your weekly limit · resets Dec 10
  at 4pm`). `factory.py close-orphan` greps for it and writes `reason` and `not_before` into the
  `batch-result` and `handoff`.
- Usually the orchestrator is on the same account and is blocked too. Docs: an interactive session "waits in
  the open session and continues the task on its own after the limit resets" (at most three automatic
  continuations); in `-p` and background sessions the wait is not offered and the agent fails. That matches
  loop 4: the workflow agents failed rather than waited. So the design must not need the dying session to
  write anything, and it does not: per-issue outcomes are already pushed, and the next boot closes the orphan.
- Preflight budget, optional: the statusline JSON input carries `rate_limits.seven_day.used_percentage` and
  `resets_at` for subscribers. A statusline command can copy it to `~/.abx-factory/usage.json`, and the boot
  refuses to launch a batch above a threshold (say 80 %), handing off with `not_before`. Loop 4 gives a rough
  price to size that: about 1.3 M tokens per issue attempt (65.1 M / 49), scans extra. Whether the statusline
  runs in `-p` sessions is unverified; treat this as an interactive-only aid.

## 5. Migration, cheapest first

Each step is independently useful and has a check that proves it.

| # | step | size | proof it works |
|---|---|---|---|
| 0 | Close loop 4 by hand from the record: generate its ledger rows from `wf_4958e083-a5c.json` `result`; recover the 16 round-3 scanner results from `journal.jsonl` and file or drop them; post the #193 ruling and the other owed decisions as PR comments; list the 13 open PRs with a `next` each | one shift, no new code | `INDEX.md` has a loop 4 section; no owed decision exists only in the conversation |
| 1 | Fix B1 and B2 in `burn-down.js`; return the slim result with a `status` field | ~40 lines | a 1-issue smoke batch; then a run where you skip two agents by hand returns `interrupted` and starts nothing new |
| 2 | Gatekeeper writes and pushes `outcome.json` before merging; add `ledger.py`; delete the wrap-up agent (its issue filing moves to the orchestrator's check step) | schema + ~80 lines | `ledger.py` run twice gives an identical `INDEX.md`; kill a batch mid-issue and the merged issues still have rows |
| 3 | `factory.py status | plan`, the loop-record issue, the `/factory` skill, the `AGENTS.md` pointer | ~200 lines + the skill | **the crash drill**: start a batch, kill the session, open a new one, run `/factory status`. Its plan must match what a human derives from GitHub, with zero conversation history |
| 4 | Batches of 8; `/devel-loop-workflow` steps 4–7 become phases the skill calls | skill text | a full loop 5 run as 6+ shifts, none of which compacts |
| 5 | `SessionStart` hook (`startup|resume|compact`) printing `factory.py status --brief` | 10 lines of settings, via the learning-step review since it touches `.claude/settings.json` | force `/compact` in a test session and ask it what is pending |
| 6 | Headless runner: `while factory.py has-work; do claude -p "/factory"; sleep …; done`, honouring `not_before` | 15 lines of shell | only after a smoke test answers the three unverified points in section 7 |
| 7 | Throughput: file product issues to (a) key `ALL_CHECKS` by name, (b) make the CDP port env-configurable, then narrow the lane-A lock from "the whole issue" to "the integration run" | product PRs through the normal pipeline | lane overlap measured from the next run record. Caveat: concurrent throwaway Chromes may disturb the frontmost/focus checks; test before trusting |

Steps 0–3 remove every crash and compaction failure in the brief. Steps 4–5 remove the compaction exposure.
Step 6 is convenience. Step 7 is where the hours are.

### What I would not build

- **Agent teams.** Experimental, off by default, "no session resumption" for in-process teammates, one team per
  session, and not available in `-p`. Wrong direction for crash tolerance.
- **Cloud scheduled tasks / routines as the runner.** Docs: they run on Anthropic-managed infrastructure from a
  fresh clone, with no local files. The factory needs this Mac's Chrome.
- **`/loop` or session cron as the outer loop.** Session-scoped tasks stop when the session exits and the loop
  lives in the same context, so it does not address compaction.
- **A daemon, database, queue service or dashboard.** GitHub plus two JSON shapes is enough for one human.
- **A PreCompact rescue as the main mechanism.** It improves a summary; the fix is to not depend on one.
- **Long-lived per-issue owner agents**, or a PM agent that supervises PM agents.
- **A second attempt at CI as a gate.** 1 catch in 582 runs.
- **A lease protocol on GitHub.** One machine, one local lockfile.
- **More scan capacity** until the inflow question (S8) has an answer.

## 6. "Did this produce better software?"

The shape change makes the question easier to ask but does not answer it. 474 → 769 unit tests and 40 merges
are activity. Three measures the new files make nearly free, for the walkthrough:

- **Escape rate**: issues filed against code merged in an earlier loop (a `self-repair` or bug issue whose cited
  file:line was last touched by a factory PR), and reverts. `outcome.json` gives the join.
- **Cost per landed change**: tokens and wall hours per merge, per loop, from `batch-result` events
  (loop 4: about 1.6 M tokens and 2.6 h per merge).
- **A fixed outside check**: the same small set of naive-agent tasks from `ACCEPTANCE.md` on local pages at
  the start and end of each loop. This is the only one of the three that measures the product rather than the
  factory.

And one owner decision the loop record should force at `new-loop`: with 141 open issues, 97 of them created
during loop 4 by the factory itself, which ten matter. A cap spent in filer order is the factory choosing its own work.

## 7. Grounding

Confirmed in this repo or on this machine:

| claim | source |
|---|---|
| Workflow script API: `agent()` returns null on user skip or terminal API error; scripts have no filesystem access and no `Date.now()`; resume replays the longest unchanged prefix; `journal.jsonl` holds each agent's return value | Workflow authoring reference loaded in this session; journals on disk |
| Workflow agents receive the same project instruction files as the session | same reference |
| Run records persist at `<project>/<session>/workflows/wf_*.json` with `logs`, `result`, `status`, tokens | read directly |
| `claude` 2.1.337 has `-p`, `--output-format`, `--permission-mode`, `--resume`, `--continue`, `--session-id`, `--worktree`, `--max-budget-usd`, `--append-system-prompt`, `--allowedTools` | `claude --help` |
| `gh issue create/comment/list/view`, `gh pr create/edit/ready/merge/view/diff/checks/list` are allowed | `.claude/settings.json` |
| `AGENTS.md` is loaded as project instructions here | this session's injected context |

From the Claude Code docs (code.claude.com/docs/en/…; read through a sub-agent, quotes near-verbatim):

| claim | page |
|---|---|
| `claude -p` runs user-invoked skills when the prompt starts with `/skill-name` | headless |
| Workflows are documented; "Resumable in the same session"; "In a fresh session, Claude has no earlier run to relaunch"; available in `-p` if `Workflow` is allowed | workflows |
| At a usage limit an interactive session waits and continues after reset (max three automatic continuations); `-p` and background runs do not wait | interactive-mode, errors, workflows |
| Hook events include SessionStart (matchers startup, resume, clear, compact, fork), PreCompact, PostCompact, SessionEnd, Stop, StopFailure; SessionStart stdout becomes context; PreCompact stdout becomes instructions for the summary; SessionStart takes command and mcp_tool hooks only | hooks |
| After compaction: project-root instruction file re-read from disk, auto memory reloaded, invoked skill bodies re-added up to token limits, SessionStart `compact` hooks run again | context-window, memory |
| Session-scoped scheduled tasks stop when the session exits; recurring ones expire after 30 days | scheduled-tasks |
| Cloud scheduled tasks run from a fresh clone with no local files; Desktop local tasks fire only while the app is open and the Mac is awake | routines, desktop-scheduled-tasks |
| Subagents can nest up to three layers; `isolation: worktree`; `claude --worktree` | sub-agents, worktrees |
| Agent teams: experimental, env flag, not in `-p`, no resumption of in-process teammates | agent-teams |
| Statusline input has `rate_limits.five_hour` / `seven_day` `used_percentage` and `resets_at` for subscribers | statusline |
| Auto mode blocks force push by default; narrow allow rules stay in effect; with no human present a blocked action is denied | permission-modes, permissions |

**Unverified; test before relying on it:**

1. Whether a skill with `disable-model-invocation: true` runs from `claude -p "/factory"`. The docs say
   user-invoked skills work in `-p` and separately say such skills arrive "as plain text" when fired by `/loop`.
   Not stated for `-p`.
2. Whether a multi-hour Workflow call completes inside one `claude -p` invocation (it is a background task in
   interactive use; the docs say it is available in `-p` but I found nothing on long runs or `--max-turns`
   interaction).
3. How `claude -p` reports a usage-limit stop: the docs give "non-zero code when the run fails" and no specific
   code or result subtype.
4. Whether the permission classifier is non-deterministic. The ledger records identical commands passing and
   failing; the docs do not say either way.
5. Whether the statusline command runs in `-p` sessions.
6. Whether `/clear` in the launching session keeps a workflow run resumable. Assumed not.
7. The "32 of 33 refused" figure for loop 2: the run record shows 26 `blocked`, 6 `left-open`, 1
   `merge-refused` and nothing merged in 5.15 h, which supports the conclusion; I did not read each reason.
8. The "474 → 769 tests" figure: taken from the brief and `INDEX.md`; I did not run the suite.
