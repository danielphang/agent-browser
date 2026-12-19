## P1

### The problem

An agent can reason about a question such as "which Saturday slots are open?", but it has difficulty getting to the page that answers it. Each of these ways to get to the page has a problem:

- A plain HTTP fetch gets a stripped page or a block. It can also get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls, and bot scripts look for those calls. The frameworks also move the pointer and scroll in ways that no hand does. And they usually run in a separate headless browser that does not have your logins.
- Cloud browsers come from a data-center address, and sites distrust that address.

### The bet

The bet has three conditions:

- The agent's browser is a real Chrome on your own machine.
- Only calls that a page cannot observe drive the browser.
- Every input looks like the input of a hand.

If all three are true, sites see the same thing that they see from you. The remaining risk, which is challenges and anything that commits, goes to a human on purpose.

## P2

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

Success: The agent stops at the first sign of the challenge and tells you which window to use. Nothing tries to solve or dodge the challenge.

If it fails: If a JavaScript dialog hangs, the result is also exit 3, with `page not responding`. You close the dialog.

Evidence: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. So far, no real captcha appeared in a graded run.

## P3

abx: a browser that your agent uses the way that you do

You ask an AI agent a question, and the answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types one key at a time, and scrolls with the wheel. It reads the page and answers you. Then it hands back to you anything that needs a human: captchas, bookings, and payments.

Let an AI agent use the web for you, in a real browser, at the pace of a person, without taking over your computer or committing to anything that you did not approve.

## P4

1. Keep the inner shape. It is right, and it is the part that produced the 40 merges. The inner shape is
   issue → coder → verifier rounds → reviewer rounds → gatekeeper, plus raw evidence, a mechanical gate, and an
   independent learning reviewer.
2. The outer shape is wrong. One long conversation is the only place that holds the loop state. Also, one
   Workflow call is the unit of a whole loop, and all bookkeeping happens at the end. Yes, move to ephemeral
   orchestrators.
3. The pattern is "stateless shifts over a durable ledger". An orchestrator session lives for one batch. It boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is a re-plan from durable state, not a Workflow resume. Resume stays only as an optimization
   inside the same session.
5. Nobody acted yet on the biggest fact about throughput. In loop 4, lane A ran 307 agents for 101.2 agent-hours.
   Lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That is why the
   run was long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- The runner: The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: an interactive run pauses, but a headless run fails. The proposal also missed the 10-minute wait cap for `-p`.

- Less record: The five event kinds become two. You can derive phase and shift-start from artifacts that exist.

- Owed decisions: They move from `handoff.open_decisions` to inbox issues. Then they have one place, and you can read them there.

- Done means merged: The ledger PR closes the loop issue.

- Budget and intake: They move from optional extras to charter fields.

- Correction: The proposal said that AGENTS.md is re-read after compaction. But the docs list only the project-root CLAUDE.md, so the hook does that job.

## P6

Rule: GitHub and git are the record. Local disk and conversations are caches. A boot never needs a conversation, a
scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue, not a file in the repo, for these reasons:

- A file on `main` needs a PR for each update and a clean checkout of main. A direct push to main is outside what
  the skill authorizes.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in the allow list in `.claude/settings.json`.
- The log is append-only, so there is nothing to merge.
- The owner can read the log from a phone.

If you prefer everything in git, an alternative is a `factory-state` branch with one JSON file, plain pushes only.
It costs a second worktree and gives little in return.
