# Judge packet

For each passage: the SOURCE (with its context), then candidate rewrites labelled A–G in random order. One candidate may be identical to the source; score it like any other.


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

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate B

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block. It can also get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you when the agent's browser meets these conditions:

- It is a real Chrome on your own machine.
- It is driven only through calls a page cannot observe.
- Every input looks like a hand.

The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate C

### The problem

Agents can reason about a question like "which Saturday slots are open?" but struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser that has none of your logins.
- Cloud browsers connect from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if three things hold: the agent's browser is a real Chrome on your own machine, it is driven only through calls a page cannot observe, and every input looks like a hand. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate D

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate E

### The problem

Agents can work out "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does, and they tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if:

- the agent's browser is a real Chrome on your own machine,
- it is driven only through calls a page cannot observe, and
- every input looks like a hand.

The remaining risk goes to a human on purpose: challenges, and anything that commits.


## P1 candidate F

### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- Cloud browsers come from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand. The remaining risk goes to a human on purpose: challenges and anything that commits.


## P1 candidate G

### The problem

Agents can reason about a question like "which Saturday slots are open?", but they struggle to reach the page that answers it. Each way of reaching it falls short:

- **A plain HTTP fetch** gets a stripped page or a block, and it can get your real account flagged.
- **Automation frameworks such as Playwright and Puppeteer** send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins.
- **Cloud browsers** come from a data-centre address that sites distrust.

### The bet

Suppose the agent's browser:

- is a real Chrome on your own machine,
- is driven only through calls a page cannot observe, and
- sends every input the way a hand would.

Then sites see what they would see from you. The remaining risk is handed to a human on purpose: challenges, and anything that commits.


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

**Success**: The agent stops at the first sign of the challenge and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3, with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No graded run has shown a real captcha yet.


## P2 candidate B

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks test block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate C

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also causes exit 3, with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate D

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks for block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate E

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also makes abx exit 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate F

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


## P2 candidate G

### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops on the first sign and names the window to use. Nothing tries to solve or dodge it.

**If it fails**: A hung JavaScript dialog also exits 3 with `page not responding`, and you close it.

**Evidence**: Local checks for block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.


---

# P3
Context: the title, opening paragraph and one-line purpose statement of the abx product brief. Readers: someone new to the project.

## SOURCE

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate A

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page and answers you. It hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate B

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer lives on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate C

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate D

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

abx lets an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate E

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate F

abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac, moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, and payments.

Let an AI agent use the web for you in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.


## P3 candidate G

abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac, moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page and answers you. It hands back anything that needs a human: captchas, bookings, payments.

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

1. Keep the inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate, independent learning reviewer). It is right and produced the 40 merges.
2. The outer shape is wrong: one long conversation is the only holder of loop state, and one Workflow call is the unit of a whole loop with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. Use **stateless shifts over a durable ledger**. An orchestrator session lives for one batch, boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Recover from a crash by re-planning from durable state. Workflow resume stays as a same-session optimisation only.
5. Nobody has acted on the biggest throughput fact: in loop 4, lane A ran 307 agents for 101.2 agent-hours, and lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That made the run long enough to meet a weekly limit.


## P4 candidate B

1. Keep the inner shape. It is right, and it produced the 40 merges. The inner shape is issue → coder → verifier
   rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate, independent learning reviewer.
2. Yes, move to ephemeral orchestrators. The outer shape is wrong. One long conversation is the only holder of loop
   state. One Workflow call is the unit of a whole loop, with all bookkeeping at the end.
3. Use **stateless shifts over a durable ledger**. An orchestrator session lives for one batch and boots from a
   skill. It rebuilds its picture from GitHub plus per-issue files. It writes a handoff before it stops.
4. Recover from a crash by **re-planning from durable state**. Workflow resume stays only as a same-session
   optimisation.
5. The "two lanes" were one serial queue. This is the biggest throughput fact, and nobody has acted on it. In
   loop 4, lane A ran 307 agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. The
   single queue made the run long enough to meet a weekly limit.


## P4 candidate C

1. Keep the inner shape: issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a mechanical gate, and an independent learning reviewer. This shape is right, and it produced the 40 merges.
2. Move to ephemeral orchestrators. The outer shape is wrong: one long conversation alone holds loop state, and one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Use **stateless shifts over a durable ledger**. An orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Recover from a crash by **re-planning from durable state**. Keep Workflow resume only as a same-session optimisation.
5. The biggest throughput fact, which nobody has acted on: the "two lanes" in loop 4 were one serial queue. Lane A ran 307 agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. The serial queue is why the run lasted long enough to meet a weekly limit.


## P4 candidate D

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


## P4 candidate E

1. The inner shape is right and produced the 40 merges. Keep it. It runs issue → coder → verifier rounds → reviewer rounds →
   gatekeeper, with raw evidence, a mechanical gate and an independent learning reviewer.
2. The outer shape is wrong, so yes, move to ephemeral orchestrators. Today one long conversation is the only holder
   of loop state. One Workflow call covers a whole loop, with all bookkeeping at the end.
3. The pattern is **stateless shifts over a durable ledger**. An orchestrator session lives for one batch and boots
   from a skill. It rebuilds its picture from GitHub plus per-issue files, and it writes a handoff before it stops.
4. Crash recovery **re-plans from durable state**. Workflow resume stays only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact: the "two lanes" were one serial queue. In loop 4, lane A ran 307
   agents for 101.2 agent-hours. Lane B ran 39 agents and went idle at hour 5.3 of 103. The serial queue made the run
   long enough to meet a weekly limit.


## P4 candidate F

1. Keep the inner shape: issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a mechanical gate and an independent learning reviewer. That shape produced the 40 merges.
2. Move to ephemeral orchestrators. The outer shape is wrong: one long conversation alone holds loop state, and one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Use **stateless shifts over a durable ledger**. An orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Recover from a crash by **re-planning from durable state**. Keep Workflow resume only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact. In loop 4, lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue, and that queue made the run long enough to meet a weekly limit.


## P4 candidate G

1. **Keep the inner shape.** Issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a
   mechanical gate and an independent learning reviewer. It is right, and it is the part that produced the 40 merges.
2. **Change the outer shape.** Today one long conversation is the only holder of loop state, and one Workflow call
   is the unit of a whole loop, with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. **The pattern is stateless shifts over a durable ledger.** An orchestrator session lives for one batch. It boots
   from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. **Crash recovery is re-plan from durable state, not Workflow resume.** Resume stays only as a same-session
   optimisation.
5. **The "two lanes" were one serial queue.** This is the biggest throughput fact nobody has acted on. In loop 4,
   lane A ran 307 agents for 101.2 agent-hours; lane B ran 39 agents and went idle at hour 5.3 of 103. That is why
   the run was long enough to meet a weekly limit.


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

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the five event kinds to two. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues, so they have one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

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

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Move them from optional extras to charter fields.

- **Correction.** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate D

### Review of the first factory proposal: what to change

- **The runner.** The proposal made the headless runner the goal and interactive shifts the start. The docs reverse that for limits: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. They get one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** the proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate E

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the starting point. For limits, the docs reverse that order: interactive mode pauses at a limit, and headless mode fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Record two event kinds, down from five. Phase and shift-start can be derived from artifacts that already exist.

- **Owed decisions.** Move them from `handoff.open_decisions` to inbox issues. They then have one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake.** Make them charter fields. The first proposal had them as optional extras.

- **Correction.** The first proposal said `AGENTS.md` is re-read after compaction. The docs list only the project-root `CLAUDE.md`, so the hook carries that job.


## P5 candidate F

### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the five event kinds to two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** The first proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


## P5 candidate G

### Review of the first factory proposal: what to change

- **The runner.** The proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the event kinds from five to two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** The proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.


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

The loop record is a GitHub issue, for these reasons:

- A file on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the skill authorises.
- A file on local disk is what just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, use a `factory-state` branch with one JSON file and plain pushes only. It costs a second worktree and gains little.


## P6 candidate B

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue. A file in the repo fits worse:

- A file on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the skill
  authorises.
- A file on local disk just failed.

The issue works with what exists:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, the alternative is a `factory-state` branch with one JSON file and plain pushes only.
It costs a second worktree and buys little.


## P6 candidate C

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

The loop record is a GitHub issue, for these reasons:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

Alternative if you prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second worktree and buys little.


## P6 candidate D

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad or a session directory to be correct; it may use them to be faster.

Why the loop record is a GitHub issue rather than a file:

- **A file in the repo, on `main`,** needs a PR per update and a clean main checkout. A direct push to main is
  outside what the skill authorises.
- **A file on local disk** is what just failed.
- **A GitHub issue** works with what is already allowed: `gh issue comment` and `gh issue view` are already in
  `.claude/settings.json`'s allow list. The log is append-only, so there is nothing to merge, and the owner can
  read it from a phone.

Alternative if you prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It
costs a second worktree and buys little.


## P6 candidate E

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

Why a GitHub issue for the loop record rather than a file in the repo: a file on `main` needs a PR per update
and a clean main checkout, and a direct push to main is outside what the skill authorises. A file on local disk
is what just failed. `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list,
the log is append-only so there is nothing to merge, and the owner can read it from a phone. Alternative if you
prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second
worktree and buys little.


## P6 candidate F

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a
conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue. A file was the other option, and it falls short:

- A file on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the skill
  authorises.
- A file on local disk just failed.

A GitHub issue avoids those problems:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, use a `factory-state` branch with one JSON file and plain pushes only. It costs a
second worktree and buys little.


## P6 candidate G

Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue. A file in the repo was the other option, and a file on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the skill authorises. A file on local disk is what just failed.

The issue works for these reasons:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, use a `factory-state` branch with one JSON file and plain pushes only. That branch costs a second worktree and buys little.


---

# P7
Context: the status paragraph at the top of an agent-written merge report for one abx change (a pacing wait that is too long is now refused). Readers: the project owner, checking whether the merge was sound.

## SOURCE

Status at merge (head 46bd009, the merge of origin/main 53960da): **merged under the "at the cap" branch of the merge
rule.** No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last
review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used
both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see "Deferred"), not sent to another fix wave.
RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.


## P7 candidate A

**Status at merge: merged under the "at the cap" branch of the merge rule.** Head 46bd009, the merge of
origin/main 53960da.

- No blocking finding and no failed check is open.
- The last verifier round (rvf1, round 3) passed.
- The last review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3).
- The review loop used both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see
  "Deferred") rather than sent to another fix wave.
- RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.


## P7 candidate B

Status at merge (head 46bd009, the merge of origin/main 53960da): **merged under the "at the cap" branch of the merge
rule.** No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last
review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used
both of its reviewer rounds, so RR1 and the open nits are deferred to #256 (see "Deferred"), not sent to another fix wave.
RR3 (this report lacked the last two rounds) is closed: the Gates section below is a fresh `report.py` run.


## P7 candidate C

The change merged under the "at the cap" branch of the merge rule (head 46bd009, the merge of origin/main 53960da).
No blocking finding and no failed check is open.

- The last verifier round passed (rvf1, round 3).
- The last review round passed with fixes (r2): 0 blocking, one should-fix (RR1) and two nits (RR2, RR3).

The review loop used both of its reviewer rounds. So the should-fix (RR1) and the open nits are deferred (#256; see
"Deferred"). They did not go to another fix wave. The nit that this report lacked the last two rounds is closed (RR3):
the Gates section below is a fresh `report.py` run.


## P7 candidate D

Status at merge: **merged under the "at the cap" branch of the merge rule** (head 46bd009, the merge of origin/main 53960da). No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used both of its reviewer rounds, so the should-fix and the open nits are deferred to #256 (see "Deferred") with no further fix wave. The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below is a fresh `report.py` run.


## P7 candidate E

Status at merge: **merged under the "at the cap" branch of the merge rule** (head 46bd009, the merge of origin/main 53960da). No blocking finding or failed check is open.

The last verifier round passed (rvf1, round 3). The last review round (r2) passed with fixes: 0 blocking, one should-fix (RR1), and two nits (RR2, RR3). The review loop used both of its reviewer rounds, so the should-fix (RR1) and the open nits are deferred (#256; see "Deferred"). Another fix wave was not run for them.

The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below comes from a fresh `report.py` run.


## P7 candidate F

Status at merge: **merged under the "at the cap" branch of the merge rule** (head 46bd009, the merge of origin/main
53960da). No blocking finding and no failed check is open.

- The last verifier round passed (rvf1, round 3).
- The last review round passed with fixes (r2): 0 blocking, one should-fix (RR1) and two nits (RR2, RR3).

The review loop used both of its reviewer rounds. So the should-fix (RR1) and the open nits are deferred (#256, see
"Deferred"). They did not go to another fix wave.

The nit that this report lacked the last two rounds is closed (RR3). The Gates section below is a fresh `report.py`
run.


## P7 candidate G

The change **merged under the "at the cap" branch of the merge rule.** At merge, the head was 46bd009, the merge of origin/main 53960da.

No blocking finding or failed check is open. The last verifier round (rvf1, round 3) passed. The last review round (r2) passed with fixes: 0 blocking findings, one should-fix (RR1) and two nits (RR2, RR3).

The review loop had used both of its reviewer rounds, so the should-fix (RR1) and the open nits are deferred to #256 (see "Deferred"). They were not sent to another fix wave.

The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below is a fresh `report.py` run.


---

# P8
Context: the "Deferred" section of an agent-written merge report for an abx change (`abx back` closes an adopted tab and returns to its opener). Readers: the project owner, deciding what follow-up work remains.

## SOURCE

## Deferred

Follow-up issue **#146** (Follow-up to #106):
- verifier r2 / C106-rf1-1: after the user picks "Leave" (or a slow close) the agent's state still names the closed
  tab, so the next command opens a fresh agent window instead of the opener;
- R106-1 (nit): `cmd_back` reads history before the pacer wait;
- R106-2 (nit): leftover visibility scaffolding in `test_back_close.py`.

R106-3 (stale DECISIONS.md heading) was fixed before merge. Also filed: #145 (`back` in the agent window lands on
`about:blank`; pre-existing, not changed by this PR).


## P8 candidate A

## Deferred

These items are deferred to a follow-up issue (**#146**, Follow-up to #106):

- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab. The next command then opens a fresh agent window instead of the opener (verifier r2, C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- `test_back_close.py` still has leftover visibility scaffolding (nit, R106-2).

The stale DECISIONS.md heading (R106-3) was fixed before merge.

A separate issue was also filed (#145): `back` in the agent window lands on `about:blank`. That behaviour predates this PR, and this PR does not change it.


## P8 candidate B

## Deferred

Follow-up issue **#146** (Follow-up to #106):
- verifier r2 / C106-rf1-1: after the user picks "Leave" (or a slow close) the agent's state still names the closed
  tab, so the next command opens a fresh agent window instead of the opener;
- R106-1 (nit): `cmd_back` reads history before the pacer wait;
- R106-2 (nit): leftover visibility scaffolding in `test_back_close.py`.

R106-3 (stale DECISIONS.md heading) was fixed before merge. Also filed: #145 (`back` in the agent window lands on
`about:blank`; pre-existing, not changed by this PR).


## P8 candidate C

## Deferred

Deferred to follow-up issue #146 (follow-up to #106):
- After the user picks "Leave" (or a slow close), the agent's state still names the closed tab, so the next command opens a fresh agent window and does not return to the opener (verifier r2, C106-rf1-1).
- Nit: `cmd_back` reads history before the pacer wait (R106-1).
- Nit: `test_back_close.py` has leftover visibility scaffolding (R106-2).

The stale DECISIONS.md heading (R106-3) was fixed before merge. Also filed: #145, for `back` in the agent window landing on `about:blank`. It is pre-existing, and this PR does not change it.


## P8 candidate D

## Deferred

These items are deferred to a follow-up issue (#146, "Follow-up to #106"):
- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab. The next command
  then opens a fresh agent window. It does not open the opener. (verifier r2 / C106-rf1-1)
- Nit: `cmd_back` reads history before the pacer wait (R106-1).
- Nit: `test_back_close.py` has leftover visibility scaffolding (R106-2).

A stale DECISIONS.md heading was fixed before merge (R106-3).

A separate issue is also filed (#145): `back` in the agent window lands on `about:blank`. This is pre-existing, and
this PR did not change it.


## P8 candidate E

## Deferred

These items go to a follow-up issue (#146, Follow-up to #106):

- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab. The next command then opens a fresh agent window instead of the opener (verifier r2, C106-rf1-1).
- Nit: `cmd_back` reads history before the pacer wait (R106-1).
- Nit: `test_back_close.py` has leftover visibility scaffolding (R106-2).

A stale DECISIONS.md heading (R106-3) was fixed before merge.

A separate issue was also filed (#145): `back` in the agent window lands on `about:blank`. This behaviour is pre-existing, and this PR doesn't change it.


## P8 candidate F

## Deferred

These findings move to a follow-up issue (**#146**, "Follow-up to #106"):

- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab. So the next
  command opens a fresh agent window. It does not return to the opener. (verifier r2 / C106-rf1-1)
- Nit: `cmd_back` reads history before the pacer wait (R106-1).
- Nit: `test_back_close.py` has leftover visibility scaffolding (R106-2).

A stale DECISIONS.md heading was fixed before merge (R106-3).

Also filed: `back` in the agent window lands on `about:blank` (#145). This is pre-existing, and this PR did not
change it.


## P8 candidate G

## Deferred

Deferred to follow-up issue **#146** (Follow-up to #106):

- **verifier r2 / C106-rf1-1:** after the user picks "Leave" (or after a slow close), the agent's state still names
  the closed tab, so the next command opens a fresh agent window instead of using the opener.
- **R106-1 (nit):** `cmd_back` reads history before the pacer wait.
- **R106-2 (nit):** leftover visibility scaffolding in `test_back_close.py`.

Fixed before merge: R106-3 (stale DECISIONS.md heading).

Also filed: **#145**: `back` in the agent window lands on `about:blank`. This is pre-existing and not changed by
this PR.


---

# P9
Context: the "Decisions made without you" section of an agent-written merge report for an abx change (a rich-text editor with no ARIA role now shows as a textbox line in the page outline). Readers: the project owner, reviewing choices the agents made on their own.

## SOURCE

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A contenteditable heading now shows as `textbox`
  under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew rf1's choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- Gatekeeper: the three review nits were deferred to #321 rather than given a fix wave, because none changes behaviour.


## P9 candidate A

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- **Every non-control role is renamed, not only `generic`.** A contenteditable heading now shows as `textbox`
  under the same ref.
- **A designMode document's root is left out**, so that editor gets one line: its body's.
- **Editor membership follows the control a node is listed under, not its AX parent.** A focusable node counts as
  part of an editor when the control it is listed under is editable. Its AX parent is not used, because Chrome
  ignores some wrappers inside editors.
- **`--find` also matches a line's value.** This only adds hits.
- **rf2 withdrew one of rf1's choices:** listing the text of a long textarea, input or role=textbox editor. Those
  render as they do on main.
- **Gatekeeper:** the three review nits were deferred to #321 rather than given a fix wave, because none changes
  behaviour.


## P9 candidate B

These choices are recorded in `DECISIONS.md` under "An editing host with no control role is a textbox line":

- Every role that is not a control is renamed. This covers more than `generic`. A contenteditable heading now shows
  as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- The `--find` option also matches a line's value. This only adds hits.
- An earlier choice to list the text of a long textarea, input or role=textbox editor was withdrawn (made in rf1,
  withdrawn in rf2). Those editors render as on main.
- The gatekeeper deferred the three review nits (#321) because none changes behaviour. They got no fix wave.


## P9 candidate C

These decisions are recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- The rename applies to every role that isn't a control, beyond `generic`. A contenteditable heading now shows as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent isn't used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. Matching values only adds hits.
- The choice to list the text of a long textarea, input, or role=textbox editor (made in rf1) was withdrawn in rf2. Those editors render as on main.
- The gatekeeper deferred the three review nits (to #321) because none changes behaviour. No fix wave was run for them.


## P9 candidate D

These decisions are recorded in `DECISIONS.md` under "An editing host with no control role is a textbox line":

- Every role that is not a control is renamed, `generic` included. A contenteditable heading now shows as `textbox`
  under the same ref.
- The root of a designMode document is left out. That editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is
  not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. This only adds hits.
- Long textarea, input and role=textbox editors render as on main. One fix wave chose to list their text (rf1), and
  a later one withdrew that choice (rf2).
- The gatekeeper deferred the three review nits because none changes behaviour (#321). They got no fix wave.


## P9 candidate E

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A contenteditable heading now shows as `textbox`
  under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew rf1's choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- Gatekeeper: the three review nits were deferred to #321 rather than given a fix wave, because none changes behaviour.


## P9 candidate F

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Every role that is not a control is renamed, `generic` among them. A contenteditable heading now shows as `textbox` under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Chrome ignores some wrappers inside editors, so the AX parent plays no part.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew the rf1 choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- The gatekeeper deferred the three review nits to #321 and gave them no fix wave, because none changes behaviour.


## P9 candidate G

These decisions are recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- The rename applies to any role that is not a control, not only `generic`. A contenteditable heading, for example, now shows as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. Matching the value only adds hits.
- An rf1 choice to list the text of a long textarea, input or role=textbox editor was withdrawn in rf2. Those controls render as they do on main.
- The gatekeeper deferred the three review nits to #321 because none changes behaviour. The nits got no fix wave.


---

# P10
Context: the goal and root-cause paragraphs of an agent-written merge report for one abx change (a page still loading from a slow site is no longer handed off as hung). Readers: the project owner, checking whether the merge was sound.

## SOURCE

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
`Page.enable`, the AX tree, layout, hit tests) until the new page commits. It answers browser-side calls (history,
input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). So a held read raised `TimeoutError` after 15 s, and
`Run.main` took every `TimeoutError` for a dialog or a hung page. A dialog also stops the screenshot, which is what
tells the two apart.


## P10 candidate A

**Goal.** When a site takes more than abx's 15 s call timeout to answer, its page no longer gets the exit-3 hand-off (`page not responding (JS dialog open, or page hung)`). Exit 3 remains for a page that a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads, `Page.enable`, the AX tree, layout, hit tests) until the new page commits. Chrome answers browser-side calls (history, input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`).

A held read therefore raised `TimeoutError` after 15 s, and `Run.main` treated every `TimeoutError` as a dialog or a hung page. A dialog also stops the screenshot, so the screenshot tells the two cases apart.


## P10 candidate B

**Goal.** A page whose site takes more than abx's 15 s call timeout to answer no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page that a JS dialog or a busy script
holds.

**Root cause.** Once a cross-document navigation has started, and until the new page commits, Chrome treats calls
in two ways (`r1-coder/repro/spike_calls.txt`):

- It holds every call that reaches the page: reads, `Page.enable`, the AX tree, layout, hit tests.
- It answers browser-side calls at once: history, input, a screenshot.

So a held read raised `TimeoutError` after 15 s, and `Run.main` took every `TimeoutError` for a dialog or a hung
page. A dialog also stops the screenshot, which is what tells the two apart.


## P10 candidate C

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
`Page.enable`, the AX tree, layout, hit tests) until the new page commits. It answers browser-side calls (history,
input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). So a held read raised `TimeoutError` after 15 s, and
`Run.main` took every `TimeoutError` for a dialog or a hung page. A dialog also stops the screenshot, which is what
tells the two apart.


## P10 candidate D

**Goal.** A page no longer gets the exit-3 hand-off (`page not responding (JS dialog open, or page hung)`) when its
site answers after more than abx's 15 s call timeout. Exit 3 stays for a page that a JS dialog or a busy script
holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page until
the new page commits. Those calls include reads, `Page.enable`, the AX tree, layout and hit tests. Chrome answers
browser-side calls at once, such as history, input and a screenshot (`r1-coder/repro/spike_calls.txt`).

So a held read raised `TimeoutError` after 15 s. `Run.main` took every `TimeoutError` for a dialog or a hung page.
A dialog also stops the screenshot, so the screenshot tells the two apart.


## P10 candidate E

**Goal.** When a site takes longer than abx's 15 s call timeout to answer, its page no longer gets the exit-3 hand-off (`page not responding (JS dialog open, or page hung)`). Exit 3 still applies to a page that a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads, `Page.enable`, the AX tree, layout, hit tests) until the new page commits. Chrome answers browser-side calls (history, input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). A held read therefore raised `TimeoutError` after 15 s, and `Run.main` treated every `TimeoutError` as a dialog or a hung page. A dialog also stops the screenshot, so the screenshot tells the two cases apart.


## P10 candidate F

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off
(`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
`Page.enable`, the AX tree, layout, hit tests) until the new page commits. Chrome answers browser-side calls (history,
input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). So a held read raised `TimeoutError` after 15 s, and
`Run.main` took every `TimeoutError` for a dialog or a hung page. A dialog also stops the screenshot, so the
screenshot tells the two apart.


## P10 candidate G

**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off (`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads, `Page.enable`, the AX tree, layout, hit tests) until the new page commits. It answers browser-side calls (history, input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). So a held read raised `TimeoutError` after 15 s, and `Run.main` took every `TimeoutError` for a dialog or a hung page. A dialog also stops the screenshot, so the screenshot tells the two apart.


---

# P11
Context: the "What changed" section of an agent-written merge report for one abx change (a new command lists the agent's own tab chain). Readers: the project owner, reviewing what the change touches.

## SOURCE

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows
`openerId` from the current tab up to the topmost tab still open. It prints one `- <url> · <title>` line per tab,
root first, each tab indented under the tab that opened it, and the current tab ends in `(current)`. A tab that a
tab on the chain opened without abx switching to it is listed under its opener; the tabs that tab opened are not.
A tab with no opener (one the user opened, another agent's window) is never listed. The command is not paced and
sends nothing to any page. No CDP method is added.

`skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`. `README.md` and
`DESIGN-abx.md` describe the command, and DESIGN's non-goal line now says switching tabs stays out (it would need
`Target.activateTarget` or `Page.bringToFront`, both on the never list). `DECISIONS.md` records the decision.
The rf1 fix wave corrected DESIGN, DECISIONS and INTENT: closing a tab in the middle of the chain does not cut it,
because Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1,
`rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).


## P11 candidate A

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines).

**What it does**

- Makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open.
- Prints one `- <url> · <title>` line per tab, root first, with each tab indented under the tab that opened it.
  The current tab's line ends in `(current)`.
- Lists a tab that a tab on the chain opened without abx switching to it, under its opener. The tabs that tab
  opened are not listed.
- Never lists a tab with no opener (one the user opened, another agent's window).
- Is not paced and sends nothing to any page. No CDP method is added.

**Docs**

- `skills/browser/SKILL.md` gets an `abx tabs` entry with an example, and a pointer from `back`.
- `README.md` and `DESIGN-abx.md` describe the command. DESIGN's non-goal line now says switching tabs stays out:
  it would need `Target.activateTarget` or `Page.bringToFront`, both on the never list.
- `DECISIONS.md` records the decision.

**rf1 fix wave.** It corrected DESIGN, DECISIONS and INTENT: closing a tab in the middle of the chain does not cut
the chain, because Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1,
`rf1-coder/repro-s4.txt`; confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).


## P11 candidate B

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows
`openerId` from the current tab up to the topmost tab still open. It prints one `- <url> · <title>` line per tab,
root first, each tab indented under the tab that opened it, and the current tab ends in `(current)`. A tab that a
tab on the chain opened without abx switching to it is listed under its opener; the tabs that tab opened are not.
A tab with no opener (one the user opened, another agent's window) is never listed. The command is not paced and
sends nothing to any page. No CDP method is added.

`skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`. `README.md` and
`DESIGN-abx.md` describe the command, and DESIGN's non-goal line now says switching tabs stays out (it would need
`Target.activateTarget` or `Page.bringToFront`, both on the never list). `DECISIONS.md` records the decision.
The rf1 fix wave corrected DESIGN, DECISIONS and INTENT: closing a tab in the middle of the chain does not cut it,
because Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1,
`rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).


## P11 candidate C

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open. It prints one `- <url> · <title>` line per tab, root first, each tab indented under the tab that opened it, and the current tab ends in `(current)`. A tab that a chain tab opened without abx switching to it is listed under its opener. Tabs opened from that tab are not listed. A tab with no opener (one the user opened, another agent's window) is never listed. The command is not paced and sends nothing to any page. No CDP method is added.

`skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`. `README.md` and `DESIGN-abx.md` describe the command, and DESIGN's non-goal line now says switching tabs stays out (it would need `Target.activateTarget` or `Page.bringToFront`, both on the never list). `DECISIONS.md` records the decision. The rf1 fix wave corrected DESIGN, DECISIONS and INTENT: closing a tab in the middle of the chain does not cut it, because Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1, `rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).


## P11 candidate D

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open.

The command prints one `- <url> · <title>` line per tab, root first, with each tab indented under the tab that opened it. The current tab's line ends in `(current)`.

Sometimes a tab on the chain opens a tab and abx doesn't switch to it. That tab is listed under its opener, but the tabs it opened are not. A tab with no opener (one the user opened, or another agent's window) is never listed.

The command is not paced and sends nothing to any page. The change adds no CDP method.

Documentation changes:

- `skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`.
- `README.md` and `DESIGN-abx.md` describe the command. DESIGN's non-goal line now says switching tabs stays out: it would need `Target.activateTarget` or `Page.bringToFront`, and both are on the never list.
- `DECISIONS.md` records the decision.

The rf1 fix wave corrected DESIGN, DECISIONS and INTENT (V350-1): closing a tab in the middle of the chain does not cut the chain. Chrome then reports the closed tab's opener as the opener of the tabs it opened (`rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b and S4c).


## P11 candidate E

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows
`openerId` from the current tab up to the topmost tab still open.

It prints one `- <url> · <title>` line per tab, root first. Each tab is indented under the tab that opened it. The
current tab's line ends in `(current)`.

- A tab on the chain may open a tab without abx switching to it. That tab is listed under its opener. The tabs it
  opened are not listed.
- A tab with no opener (one the user opened, another agent's window) is never listed.

The command is not paced and sends nothing to any page. No CDP method is added.

Docs changes:

- `skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`.
- `README.md` and `DESIGN-abx.md` describe the command. DESIGN's non-goal line now says switching tabs stays out.
  Switching would need `Target.activateTarget` or `Page.bringToFront`, and both are on the never list.
- `DECISIONS.md` records the decision.

A fix wave corrected DESIGN, DECISIONS and INTENT (rf1). Closing a tab in the middle of the chain does not cut it.
Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1, `rf1-coder/repro-s4.txt`,
confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).


## P11 candidate F

The new observe command `abx tabs` lists the agent's tab chain (`abx/abx/cli.py`, +20 lines).

- It makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open.
- It prints one `- <url> · <title>` line per tab, root first. Each tab is indented under the tab that opened it. The
  current tab's line ends in `(current)`.
- If a tab on the chain opened a tab and abx did not switch to it, that tab is listed under its opener. The tabs that
  tab opened are not listed.
- A tab with no opener (one the user opened, another agent's window) is never listed.
- The command is not paced and sends nothing to any page. No CDP method is added.

Docs changed as follows:

- `skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`.
- `README.md` and `DESIGN-abx.md` describe the command.
- DESIGN's non-goal line now says switching tabs stays out. Switching would need `Target.activateTarget` or
  `Page.bringToFront`, and both are on the never list.
- `DECISIONS.md` records the decision.

Closing a tab in the middle of the chain does not cut the chain. Chrome then reports the closed tab's opener as the
opener of the tabs it opened. A fix wave corrected DESIGN, DECISIONS and INTENT on this point (rf1; V350-1,
`rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).


## P11 candidate G

`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open.

The command prints one `- <url> · <title>` line per tab, root first. Each tab is indented under the tab that opened it, and the current tab's line ends in `(current)`. When a tab on the chain opens a tab and abx doesn't switch to it, the new tab is listed under its opener, but the tabs that the new tab opened are not listed. A tab with no opener (one the user opened, another agent's window) is never listed. The command isn't paced and sends nothing to any page. The change adds no CDP method.

The docs change as follows:

- `skills/browser/SKILL.md` gains an `abx tabs` entry with an example, and the `back` entry points to it.
- `README.md` and `DESIGN-abx.md` describe the command. DESIGN's non-goal line now says switching tabs stays out: it would need `Target.activateTarget` or `Page.bringToFront`, and both are on the never list.
- `DECISIONS.md` records the decision.

The fix wave (rf1) corrected DESIGN, DECISIONS, and INTENT: closing a tab in the middle of the chain doesn't cut the chain. Chrome then reports the closed tab's opener as the opener of the tabs the closed tab opened (V350-1, `rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).


---

# P12
Context: a section of the report on a second browser lane (A2) with its own integration ports; it explains two checks that failed in one A2 run. Readers: the project owner, reviewing the change.

## SOURCE

Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check
(#164 RV1). Each one logged a key-up for `e` on `latefield` or `latefield2` first. That key is the last key the
preceding `type … "late"` command sent. `keys_in` counts keys from 300 ms before a command starts
(`in_window`, `pad_ms=300`), so the likely cause is the previous command's trailing key-up landing inside the next
command's window. This cause is inferred from the logged keys and has not been reproduced. Both checks passed in
the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake; this PR ran one rerun, as its task asked.
No comment was posted on #340.


## P12 candidate A

Two typing checks failed in the parallel A2 run. Both passed in the default run and in the A2 rerun.

- The late-focus icon check (#164 V1)
- The custom-select check (#164 RV1)

Each check first logged a key-up for `e` on `latefield` or `latefield2`. That `e` is the last key the preceding
`type … "late"` command sent. `keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`).
So the likely cause is the previous command's trailing key-up landing inside the next command's window. This cause
is inferred from the logged keys and has not been reproduced.

The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake. This PR ran one rerun, as its task asked.
No comment was posted on #340.


## P12 candidate B

Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check (#164 RV1). Each logged a key-up for `e` on `latefield` or `latefield2` first. That key is the last key the preceding `type … "late"` command sent. `keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`), so the likely cause is the previous command's trailing key-up landing inside the next command's window. This cause is inferred from the logged keys and has not been reproduced. Both checks passed in the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake; this PR ran one rerun, as its task asked. No comment was posted on #340.


## P12 candidate C

Two typing checks failed in the parallel A2 run:

- the late-focus icon check (#164 V1)
- the custom-select check (#164 RV1)

**Symptom.** The first thing each check logged was a key-up for `e` on `latefield` or `latefield2`. That key is the
last key the preceding `type … "late"` command sent.

**Likely cause (inferred, not reproduced).** `keys_in` counts keys from 300 ms before a command starts
(`in_window`, `pad_ms=300`). So the likely cause is the previous command's trailing key-up landing inside the next
command's window. This cause is inferred from the logged keys and has not been reproduced.

**Other runs.** Both checks passed in the default run and in the A2 rerun. The diff changes only ports and paths.

**Process.** The new Gates rule asks for 3 repeats before a FAIL counts as a flake; this PR ran one rerun, as its
task asked. No comment was posted on #340.


## P12 candidate D

Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check
(#164 RV1). Each one logged a key-up for `e` on `latefield` or `latefield2` first. That key is the last key the
preceding `type … "late"` command sent. `keys_in` counts keys from 300 ms before a command starts
(`in_window`, `pad_ms=300`), so the likely cause is the previous command's trailing key-up landing inside the next
command's window. This cause is inferred from the logged keys and has not been reproduced. Both checks passed in
the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake; this PR ran one rerun, as its task asked.
No comment was posted on #340.


## P12 candidate E

Two typing checks failed in the parallel A2 run, likely because the previous command's trailing key-up landed inside
the next command's window. The failed checks were the late-focus icon check (#164 V1) and the custom-select check
(#164 RV1).

- Each failed check first logged a key-up for `e` on `latefield` or `latefield2`. That key is the last key the
  preceding `type … "late"` command sent.
- `keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`).

This cause is inferred from the logged keys and has not been reproduced. Both checks passed in the default run and in
the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake. This PR ran one rerun, as its task asked.
No comment was posted on #340.


## P12 candidate F

Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check (#164 RV1). Each check first logged a key-up for `e` on `latefield` or `latefield2`. That `e` is the last key the preceding `type … "late"` command sent.

Because `keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`), the likely cause is the previous command's trailing key-up landing inside the next command's window. This cause is inferred from the logged keys and has not been reproduced. Both checks passed in the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake. This PR ran one rerun, as its task asked. No comment was posted on the #340 thread.


## P12 candidate G

Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check (#164 RV1). Each check first logged a key-up for `e` on `latefield` or `latefield2`. That key is the last key the preceding `type … "late"` command sent.

`keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`). The likely cause is therefore the previous command's trailing key-up landing inside the next command's window. This cause is inferred from the logged keys and has not been reproduced.

Both checks passed in the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake. This PR ran one rerun, as its task asked. No comment was posted on #340.
