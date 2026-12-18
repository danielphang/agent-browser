## P1

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no human hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Suppose the agent's browser meets these conditions:

- It is a real Chrome on your own machine.
- It is driven only through calls a page cannot observe.
- Every input looks like a human hand made it.

Then sites see what they would see from you. abx hands the remaining risk to a human on purpose: challenges, and anything that commits.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success.** The agent stops on the first sign of the challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails.** If a JavaScript dialog hangs, abx also exits 3 with `page not responding`, and you close the dialog.

**Evidence.** Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

abx, a browser your agent uses the way you would

You ask an AI agent a question that a website answers. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types one key at a time and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4

1. Keep the inner shape. It is right, and it is the part that produced the 40 merges. In the inner shape, an issue goes to a coder, then through verifier rounds and reviewer rounds, then to a gatekeeper. It also has raw evidence, a mechanical gate and an independent learning reviewer.
2. The outer shape is wrong. One long conversation is the only holder of loop state. One Workflow call is the unit of a whole loop, with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**. An orchestrator session lives for one batch. It boots from a skill and rebuilds what it knows from GitHub plus per-issue files. It writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Workflow resume stays only as an optimisation within the same session.
5. Nobody has acted on the biggest throughput fact. In loop 4, lane A ran 307 agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That is why the run was long enough to meet a weekly limit.

## P5

### What to change in the first factory proposal

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. The Claude Code docs reverse that for limits. At a limit, an interactive session pauses and a headless session fails. The first proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions.** Owed decisions move from `handoff.open_decisions` to inbox issues. Inbox issues give them one home, which you can read.

- **Done means merged.** The ledger pull request closes the loop issue.

- **Budget and intake.** Budget and intake move from optional extras to charter fields.

- **Correction.** The first proposal said AGENTS.md is re-read after compaction. The Claude Code docs list only the project-root CLAUDE.md, so the hook does that job.

## P6

**Rule.** GitHub and git are the record. Local disk and conversations are caches.

A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue rather than a file in the repo. A file has these problems:

- A file on `main` needs a pull request per update and a clean main checkout. A direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.

A GitHub issue has these advantages:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file, updated with plain pushes only. It costs a second worktree and adds little.
