# Judge packet

For each passage: the SOURCE (with its context), then candidate rewrites labelled A–F in random order. One candidate may be identical to the source; score it like any other.


---

# P1
Context: product brief for abx, a CLI that lets an AI agent drive a real, visible Chrome on the user's Mac like a person. Readers: someone new to the project.

## SOURCE

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate A

### The problem

An agent can reason about "which Saturday slots are open?", but it struggles to reach the page that answers the question. Each usual route falls short:

- **A plain HTTP fetch** gets a stripped page or a block, and it can get your real account flagged.
- **Automation frameworks** such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser that has none of your logins.
- **Cloud browsers** come from a data-centre address, which sites distrust.

### The bet

Suppose the agent's browser is a real Chrome on your own machine, it is driven only through calls a page cannot observe, and every input looks like a hand. Then sites see what they would see from you.

Whatever risk remains is handed to a human on purpose: challenges, and anything that commits.


## P1 candidate B

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. Each route to that page has a problem:

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if all three of these hold:

- The agent's browser is a real Chrome on your own machine.
- The browser is driven only through calls a page cannot observe.
- Every input looks like a hand.

The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate C

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. Each common way in has a catch:

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate D

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it:

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges, and anything that commits.


## P1 candidate E

### The problem

Agents struggle to reach the page that answers a question like "which Saturday slots are open?", even though they can reason about the question. The alternatives each fall short:

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if three things hold:

- The agent's browser is a real Chrome on your own machine.
- It is driven only through calls a page cannot observe.
- Every input looks like a hand.

By design, the remaining risk goes to a human: challenges and anything that commits.


## P1 candidate F

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.


---

# P2
Context: one "critical user journey" card in the abx product brief. abx exits with code 3 to hand a page to the human. Readers: someone new to the project.

## SOURCE

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks for block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate A

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks for block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate B

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate C

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3, with `page not responding`, and you close it.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate D

### Hand a challenge to the person

**Trigger:** the site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success:** the agent stops at the first sign of the challenge and tells you which window to use. Nothing tries to solve the challenge or get around it.

**If it fails:** a hung JavaScript dialog also exits 3, with `page not responding`. You close the dialog.

**Evidence:** local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate E

### Hand a challenge to the person

When the site shows "Just a moment…" or a captcha, this happens:

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate F

### Hand a challenge to the person

When the site shows "Just a moment…" or a captcha:

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign of the challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


---

# P3
Context: the title, opening paragraph and one-line purpose statement of the abx product brief. Readers: someone new to the project.

## SOURCE

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate A

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate B

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. Then it reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate C

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac, moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate D

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate E

# abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer lives on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page and answers you. Anything that needs a human (captchas, bookings, payments) it hands back to you.

Let an AI agent use the web on your behalf: in a real browser, at a person's pace, without taking over your computer, and without committing to anything you didn't approve.


## P3 candidate F

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


---

# P4
Context: opening summary of a design review of the "factory" (AI agents that build abx by working GitHub issues). The owner is one human. Readers: the owner deciding what to change.

## SOURCE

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


## P4 candidate A

1. The inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate, independent learning reviewer) is right, and it is the part that produced the 40 merges. Keep it.
2. The outer shape is wrong. One long conversation is the only place loop state lives, and one Workflow call is the unit of a whole loop, with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**. An orchestrator session lives for one batch: it boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Resume stays only as a same-session optimisation.
5. The biggest throughput fact nobody has acted on: in loop 4, lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue, which is why the run was long enough to meet a weekly limit.


## P4 candidate B

1. The inner shape is right, and it is the part that produced the 40 merges. Keep it. That shape is issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a mechanical gate and an independent learning reviewer.
2. The outer shape is wrong. One long conversation is the only holder of loop state, and one Workflow call is the unit of a whole loop, with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. The pattern is **stateless shifts over a durable ledger**. An orchestrator session lives for one batch: it boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Crash recovery is **re-plan from durable state**, not Workflow resume. Resume stays, but only as a same-session optimisation.
5. The biggest throughput fact nobody has acted on: in loop 4, lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue, which is why the run was long enough to meet a weekly limit.


## P4 candidate C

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


## P4 candidate D

1. Keep the inner shape. It is right, and it is the part that produced the 40 merges. The inner shape is
   issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a mechanical gate and an
   independent learning reviewer.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong: one long conversation alone holds loop state,
   and one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Use the pattern **stateless shifts over a durable ledger**. An orchestrator session lives for one batch. It
   boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. To recover from a crash, **re-plan from durable state**, not Workflow resume. Keep resume only as a
   same-session optimisation.
5. Nobody has acted on the biggest throughput fact: in loop 4, the "two lanes" were one serial queue. Lane A ran
   307 agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. That serial queue is
   why the run was long enough to meet a weekly limit.


## P4 candidate E

1. Keep the inner shape: issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a mechanical gate, and an independent learning reviewer. It is right, and it is the part that produced the 40 merges.
2. Yes, move to ephemeral orchestrators, because the outer shape is wrong. One long conversation alone holds loop state, and one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Use the pattern **stateless shifts over a durable ledger**. An orchestrator session lives for one batch, boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. For crash recovery, **re-plan from durable state** instead of using Workflow resume. Resume stays only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact: the "two lanes" in loop 4 were one serial queue. Lane A ran 307 agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. The single queue is why the run was long enough to meet a weekly limit.


## P4 candidate F

1. **Keep the inner shape.** The inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate, independent learning reviewer) is right, and it is the part that produced the 40 merges.
2. **Change the outer shape: yes, move to ephemeral orchestrators.** The outer shape is wrong. One long conversation is the only holder of loop state, and one Workflow call is the unit of a whole loop, with all the bookkeeping at the end.
3. **The pattern is stateless shifts over a durable ledger.** An orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. **Recover from a crash by re-planning from durable state, not by Workflow resume.** Resume stays only as a same-session optimisation.
5. **The biggest throughput fact, which nobody has acted on:** in loop 4, lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That is why the run was long enough to meet a weekly limit.


---

# P5
Context: a later review of that first factory proposal, listing what it should change. "It" is the first proposal; "the docs" are the Claude Code documentation. Readers: the owner.

## SOURCE

### Review of the first factory proposal: what to change

- **The runner.** It treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. It also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. One home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** it said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate A

### What to change in the first factory proposal

The first proposal needs six changes:

- **Runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.
- **Record.** Five event kinds become two. Phase and shift-start can be derived from existing artifacts.
- **Owed decisions.** They move from `handoff.open_decisions` to inbox issues, which give them one home that you can read.
- **Done.** Done means merged: the ledger PR closes the loop issue.
- **Budget and intake.** They become charter fields instead of optional extras.
- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate B

### Review of the first factory proposal: what to change

- **The runner.** It treated the headless runner as the goal and interactive shifts as the start. The docs reverse that for limits: interactive pauses, headless fails. It also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. One home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** it said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate C

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from existing artifacts.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** The first proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.


## P5 candidate D

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **A smaller record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues, so they have one home, and you can read it.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate E

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues, so they have one home, and you can read it.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate F

### Review of the first factory proposal: what to change

- **Runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs point the other way: an interactive session pauses at a limit, and a headless one fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Make them charter fields instead of optional extras.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


---

# P6
Context: from the factory proposal, the rule for where loop state lives and why the loop record is a GitHub issue. Readers: the owner and engineers.

## SOURCE

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo: a file on `main` needs a PR per update
and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk
is what just failed. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list,
the log is append-only so there is nothing to merge, and the owner can read it from a phone. Alternative if you
prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second
worktree and buys little.


## P6 candidate A

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue rather than a file in the repo, for these reasons:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only. It costs a second worktree and buys little.


## P6 candidate B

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


## P6 candidate C

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only. It costs a second worktree and buys little.


## P6 candidate D

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo: a file on `main` needs a PR per update
and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk
is what just failed. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list,
the log is append-only so there is nothing to merge, and the owner can read it from a phone. Alternative if you
prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second
worktree and buys little.


## P6 candidate E

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue, not a file. A file on `main` needs a PR per update and a clean main checkout,
and the skill doesn't authorise a direct push to main. A file on local disk is what just failed.

A GitHub issue fits for three reasons:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file, using plain
pushes only. It costs a second worktree and buys little.


## P6 candidate F

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why the loop record is a GitHub issue rather than a file in the repo:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only. It costs a second worktree and buys little.
