## P1

### The problem

An agent can reason about "which Saturday slots are open?", but it struggles to reach the page that answers the question. Each usual route falls short:

- **A plain HTTP fetch** gets a stripped page or a block, and it can get your real account flagged.
- **Automation frameworks** such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser that has none of your logins.
- **Cloud browsers** come from a data-centre address, which sites distrust.

### The bet

Suppose the agent's browser is a real Chrome on your own machine, it is driven only through calls a page cannot observe, and every input looks like a hand. Then sites see what they would see from you.

Whatever risk remains is handed to a human on purpose: challenges, and anything that commits.

## P2

### Hand a challenge to the person

**Trigger:** the site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success:** the agent stops at the first sign of the challenge and tells you which window to use. Nothing tries to solve the challenge or get around it.

**If it fails:** a hung JavaScript dialog also exits 3, with `page not responding`. You close the dialog.

**Evidence:** local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3

# abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer lives on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page and answers you. Anything that needs a human (captchas, bookings, payments) it hands back to you.

Let an AI agent use the web on your behalf: in a real browser, at a person's pace, without taking over your computer, and without committing to anything you didn't approve.

## P4

1. **Keep the inner shape.** The inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate, independent learning reviewer) is right, and it is the part that produced the 40 merges.
2. **Change the outer shape: yes, move to ephemeral orchestrators.** The outer shape is wrong. One long conversation is the only holder of loop state, and one Workflow call is the unit of a whole loop, with all the bookkeeping at the end.
3. **The pattern is stateless shifts over a durable ledger.** An orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. **Recover from a crash by re-planning from durable state, not by Workflow resume.** Resume stays only as a same-session optimisation.
5. **The biggest throughput fact, which nobody has acted on:** in loop 4, lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That is why the run was long enough to meet a weekly limit.

## P5

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues, so they have one home, and you can read it.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6

**Rule: GitHub and git are the record. Local disk and conversations are caches.**

A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

**Why the loop record is a GitHub issue, not a file**

- A file in the repo on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.

A GitHub issue avoids both:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

**Alternative, if you prefer everything in git:** a `factory-state` branch with one JSON file, using plain pushes only. It costs a second worktree and buys little.
