## P1
Context: product brief for abx, a CLI that lets an AI agent drive a real, visible Chrome on the user's Mac like a person. Readers: someone new to the project.
Source: product brief, "Why it exists"

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.

## P2
Context: one "critical user journey" card in the abx product brief. abx exits with code 3 to hand a page to the human. Readers: someone new to the project.
Source: product brief, CUJ 4 card

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks for block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3
Context: the title, opening paragraph and one-line purpose statement of the abx product brief. Readers: someone new to the project.
Source: product brief, hero and one-line intro

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4
Context: opening summary of a design review of the "factory" (AI agents that build abx by working GitHub issues). The owner is one human. Readers: the owner deciding what to change.
Source: factory proposal, "Answer in five lines"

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

## P5
Context: a later review of that first factory proposal, listing what it should change. "It" is the first proposal; "the docs" are the Claude Code documentation. Readers: the owner.
Source: outer-loop options, review: what to change

### Review of the first factory proposal: what to change

- **The runner.** It treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. It also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. One home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** it said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6
Context: from the factory proposal, the rule for where loop state lives and why the loop record is a GitHub issue. Readers: the owner and engineers.
Source: factory proposal, where state lives (rule and rationale)

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo: a file on `main` needs a PR per update
and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk
is what just failed. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list,
the log is append-only so there is nothing to merge, and the owner can read it from a phone. Alternative if you
prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second
worktree and buys little.

## P7
Context: the status paragraph at the top of an agent-written merge report for one abx change (a pacing wait that is too long is now refused). Readers: the project owner, checking whether the merge was sound.
Source: evidence/issues/189-paced-wait-limit/REPORT.md, opening status

Status at merge (head 46bd009, the merge of origin/main 53960da): **merged under the "at the cap" branch of the merge
rule.** No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last
review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used
both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see "Deferred"), not sent to another fix wave.
RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.

## P8
Context: the "Deferred" section of an agent-written merge report for an abx change (`abx back` closes an adopted tab and returns to its opener). Readers: the project owner, deciding what follow-up work remains.
Source: evidence/issues/106-close-tab-opener/REPORT.md, Deferred

## Deferred

Follow-up issue **#146** (Follow-up to #106):
- verifier r2 / C106-rf1-1: after the user picks "Leave" (or a slow close) the agent's state still names the closed
  tab, so the next command opens a fresh agent window instead of the opener;
- R106-1 (nit): `cmd_back` reads history before the pacer wait;
- R106-2 (nit): leftover visibility scaffolding in `test_back_close.py`.

R106-3 (stale DECISIONS.md heading) was fixed before merge. Also filed: #145 (`back` in the agent window lands on
`about:blank`; pre-existing, not changed by this PR).

## P9
Context: the "Decisions made without you" section of an agent-written merge report for an abx change (a rich-text editor with no ARIA role now shows as a textbox line in the page outline). Readers: the project owner, reviewing choices the agents made on their own.
Source: evidence/issues/286-contenteditable-textbox/REPORT.md, Decisions made without you


Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A contenteditable heading now shows as `textbox`
  under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew rf1's choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- Gatekeeper: the three review nits were deferred to #321 rather than given a fix wave, because none changes behaviour.
