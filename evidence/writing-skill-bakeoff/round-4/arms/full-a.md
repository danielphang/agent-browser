## P1
### The problem

Agents can reason about a question like "which Saturday slots are open?" but struggle to reach the page that answers it.

- A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged.
- Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for. They move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser that has none of your logins.
- Cloud browsers connect from a data-centre address that sites distrust.

### The bet

Sites see what they would see from you if three things hold: the agent's browser is a real Chrome on your own machine, it is driven only through calls a page cannot observe, and every input looks like a hand. The remaining risk goes to a human on purpose: challenges and anything that commits.

## P2
### Hand a challenge to the person

The site shows "Just a moment…" or a captcha.

```
click → exit 3: challenge → agent stops and asks
→ you solve it → "continue" → snapshot → carry on
```

**Success**: The agent stops at the first sign of a challenge and names the window to use. Nothing tries to solve or dodge the challenge.

**If it fails**: A hung JavaScript dialog also makes abx exit 3 with `page not responding`. You close the dialog.

**Evidence**: Local checks cover block pages, a challenge served with HTTP 429, and blocking alerts. No real captcha has appeared in a graded run yet.

## P3
abx: a browser your agent uses the way you would

You ask an AI agent a question whose answer is on a website. The agent opens its own visible Chrome on your Mac. It moves a pointer along a curve, types key by key, and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

abx lets an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4
1. Keep the inner shape: issue → coder → verifier rounds → reviewer rounds → gatekeeper, with raw evidence, a mechanical gate and an independent learning reviewer. That shape produced the 40 merges.
2. Move to ephemeral orchestrators. The outer shape is wrong: one long conversation alone holds loop state, and one Workflow call covers a whole loop, with all bookkeeping at the end.
3. Use **stateless shifts over a durable ledger**. An orchestrator session lives for one batch. It boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Recover from a crash by **re-planning from durable state**. Keep Workflow resume only as a same-session optimisation.
5. Nobody has acted on the biggest throughput fact. In loop 4, lane A ran 307 agents for 101.2 agent-hours, while lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue, and that queue made the run long enough to meet a weekly limit.

## P5
### Review of the first factory proposal: what to change

- **The runner.** The first proposal treated the headless runner as the goal and interactive shifts as the start. For limits, the docs reverse that order: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Cut the five event kinds to two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. That gives them one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** The first proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6
Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct. It may use them to be faster.

The loop record is a GitHub issue. A file in the repo was the other option, and a file on `main` needs a PR per update and a clean main checkout. A direct push to main is outside what the skill authorises. A file on local disk is what just failed.

The issue works for these reasons:

- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

If you prefer everything in git, use a `factory-state` branch with one JSON file and plain pushes only. That branch costs a second worktree and buys little.

## P7
The change **merged under the "at the cap" branch of the merge rule.** At merge, the head was 46bd009, the merge of origin/main 53960da.

No blocking finding or failed check is open. The last verifier round (rvf1, round 3) passed. The last review round (r2) passed with fixes: 0 blocking findings, one should-fix (RR1) and two nits (RR2, RR3).

The review loop had used both of its reviewer rounds, so the should-fix (RR1) and the open nits are deferred to #256 (see "Deferred"). They were not sent to another fix wave.

The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below is a fresh `report.py` run.

## P8
## Deferred

These items are deferred to a follow-up issue (**#146**, Follow-up to #106):

- After the user picks "Leave" (or after a slow close), the agent's state still names the closed tab. The next command then opens a fresh agent window instead of the opener (verifier r2, C106-rf1-1).
- `cmd_back` reads history before the pacer wait (nit, R106-1).
- `test_back_close.py` still has leftover visibility scaffolding (nit, R106-2).

The stale DECISIONS.md heading (R106-3) was fixed before merge.

A separate issue was also filed (#145): `back` in the agent window lands on `about:blank`. That behaviour predates this PR, and this PR does not change it.

## P9
These decisions are recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- The rename applies to any role that is not a control, not only `generic`. A contenteditable heading, for example, now shows as `textbox` under the same ref.
- The root of a designMode document is left out, so that editor gets one line: its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. The node's AX parent is not used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. Matching the value only adds hits.
- An rf1 choice to list the text of a long textarea, input or role=textbox editor was withdrawn in rf2. Those controls render as they do on main.
- The gatekeeper deferred the three review nits to #321 because none changes behaviour. The nits got no fix wave.

## P10
**Goal.** When a site takes more than abx's 15 s call timeout to answer, its page no longer gets the exit-3 hand-off (`page not responding (JS dialog open, or page hung)`). Exit 3 remains for a page that a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads, `Page.enable`, the AX tree, layout, hit tests) until the new page commits. Chrome answers browser-side calls (history, input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`).

A held read therefore raised `TimeoutError` after 15 s, and `Run.main` treated every `TimeoutError` as a dialog or a hung page. A dialog also stops the screenshot, so the screenshot tells the two cases apart.

## P11
`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open.

The command prints one `- <url> · <title>` line per tab, root first, with each tab indented under the tab that opened it. The current tab's line ends in `(current)`.

Sometimes a tab on the chain opens a tab and abx doesn't switch to it. That tab is listed under its opener, but the tabs it opened are not. A tab with no opener (one the user opened, or another agent's window) is never listed.

The command is not paced and sends nothing to any page. The change adds no CDP method.

Documentation changes:

- `skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`.
- `README.md` and `DESIGN-abx.md` describe the command. DESIGN's non-goal line now says switching tabs stays out: it would need `Target.activateTarget` or `Page.bringToFront`, and both are on the never list.
- `DECISIONS.md` records the decision.

The rf1 fix wave corrected DESIGN, DECISIONS and INTENT (V350-1): closing a tab in the middle of the chain does not cut the chain. Chrome then reports the closed tab's opener as the opener of the tabs it opened (`rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b and S4c).

## P12
Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check (#164 RV1). Each check first logged a key-up for `e` on `latefield` or `latefield2`. That key is the last key the preceding `type … "late"` command sent.

`keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`). The likely cause is therefore the previous command's trailing key-up landing inside the next command's window. This cause is inferred from the logged keys and has not been reproduced.

Both checks passed in the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake. This PR ran one rerun, as its task asked. No comment was posted on #340.
