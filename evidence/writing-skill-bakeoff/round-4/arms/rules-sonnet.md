## P1
### The problem

Agents can reason about "which Saturday slots are open?", but they struggle to reach the page that answers it. A plain HTTP fetch gets a stripped page or a block, and it can get your real account flagged. Automation frameworks such as Playwright and Puppeteer send DevTools calls that bot scripts look for, and they move the pointer and scroll in ways no hand does. They also tend to run in a separate headless browser without your logins. Cloud browsers come from a data-centre address that sites distrust.

### The bet

If the agent's browser is a real Chrome on your own machine, driven only through calls a page cannot observe, and every input looks like a hand, sites see what they would see from you. The remaining risk goes to a human on purpose: challenges and anything that commits.

## P2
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
abx: a browser your agent uses the way you would

You ask an AI agent a question that lives on a website. It opens its own visible Chrome on your Mac and moves a pointer along a curve, types key by key and scrolls with the wheel. It reads the page, answers you, and hands back anything that needs a human: captchas, bookings, payments.

Let an AI agent use the web on your behalf, in a real browser, at a person's pace, without taking over your computer or committing to anything you didn't approve.

## P4
1. Keep the inner shape (issue → coder → verifier rounds → reviewer rounds → gatekeeper, raw evidence, mechanical gate, independent learning reviewer). It is right and produced the 40 merges.
2. The outer shape is wrong: one long conversation is the only holder of loop state, and one Workflow call is the unit of a whole loop with all bookkeeping at the end. Yes, move to ephemeral orchestrators.
3. Use **stateless shifts over a durable ledger**. An orchestrator session lives for one batch, boots from a skill, rebuilds its picture from GitHub plus per-issue files, and writes a handoff before it stops.
4. Recover from a crash by re-planning from durable state. Workflow resume stays as a same-session optimisation only.
5. Nobody has acted on the biggest throughput fact: in loop 4, lane A ran 307 agents for 101.2 agent-hours, and lane B ran 39 agents and went idle at hour 5.3 of 103. The "two lanes" were one serial queue. That made the run long enough to meet a weekly limit.

## P5
### Review of the first factory proposal: what to change

- **The runner.** The proposal made the headless runner the goal and interactive shifts the start. The docs reverse that for limits: interactive pauses, headless fails. The proposal also missed the 10-minute `-p` wait cap.

- **Less record.** Five event kinds become two. Phase and shift-start can be derived from artifacts that exist.

- **Owed decisions** move from `handoff.open_decisions` to inbox issues. They get one home, which you can read.

- **Done means merged.** The ledger PR closes the loop issue.

- **Budget and intake** move from optional extras to charter fields.

- **Correction:** the proposal said AGENTS.md is re-read after compaction. The docs list only the project-root CLAUDE.md, so the hook carries that job.

## P6
Rule: **GitHub and git are the record. Local disk and conversations are caches.** A boot never needs a conversation, a scratchpad, or a session directory to be correct; it may use them to be faster.

The loop record is a GitHub issue, for these reasons:

- A file on `main` needs a PR per update and a clean main checkout, and a direct push to main is outside what the skill authorises.
- A file on local disk just failed.
- `gh issue comment` and `gh issue view` are already in `.claude/settings.json`'s allow list.
- The log is append-only, so there is nothing to merge.
- The owner can read it from a phone.

Alternative if you prefer everything in git: a `factory-state` branch with one JSON file, plain pushes only. It costs a second worktree and buys little.

## P7
Status at merge: **merged under the "at the cap" branch of the merge rule** (head 46bd009, the merge of origin/main 53960da). No blocking finding and no failed check is open. The last verifier round (rvf1, round 3) passed, and the last review round (r2) passed with fixes: 0 blocking, one should-fix (RR1) and two nits (RR2, RR3). The review loop used both of its reviewer rounds, so the should-fix and the open nits are deferred to #256 (see "Deferred") with no further fix wave. The nit that this report lacked the last two rounds (RR3) is closed: the Gates section below is a fresh `report.py` run.

## P8
## Deferred

Deferred to follow-up issue #146 (follow-up to #106):
- After the user picks "Leave" (or a slow close), the agent's state still names the closed tab, so the next command opens a fresh agent window and does not return to the opener (verifier r2, C106-rf1-1).
- Nit: `cmd_back` reads history before the pacer wait (R106-1).
- Nit: `test_back_close.py` has leftover visibility scaffolding (R106-2).

The stale DECISIONS.md heading (R106-3) was fixed before merge. Also filed: #145, for `back` in the agent window landing on `about:blank`. It is pre-existing, and this PR does not change it.

## P9
Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Every role that is not a control is renamed, `generic` among them. A contenteditable heading now shows as `textbox` under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Chrome ignores some wrappers inside editors, so the AX parent plays no part.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew the rf1 choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- The gatekeeper deferred the three review nits to #321 and gave them no fix wave, because none changes behaviour.

## P10
**Goal.** A page whose site answers after more than abx's 15 s call timeout no longer gets the exit-3 hand-off (`page not responding (JS dialog open, or page hung)`). Exit 3 stays for a page a JS dialog or a busy script holds.

**Root cause.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads, `Page.enable`, the AX tree, layout, hit tests) until the new page commits. It answers browser-side calls (history, input, a screenshot) at once (`r1-coder/repro/spike_calls.txt`). So a held read raised `TimeoutError` after 15 s, and `Run.main` took every `TimeoutError` for a dialog or a hung page. A dialog also stops the screenshot, so the screenshot tells the two apart.

## P11
`abx tabs` is a new observe command (`abx/abx/cli.py`, +20 lines). It makes one `Target.getTargets` call and follows `openerId` from the current tab up to the topmost tab still open. It prints one `- <url> · <title>` line per tab, root first, each tab indented under the tab that opened it, and the current tab ends in `(current)`. A tab that a chain tab opened without abx switching to it is listed under its opener. Tabs opened from that tab are not listed. A tab with no opener (one the user opened, another agent's window) is never listed. The command is not paced and sends nothing to any page. No CDP method is added.

`skills/browser/SKILL.md` gets an `abx tabs` entry with an example and a pointer from `back`. `README.md` and `DESIGN-abx.md` describe the command, and DESIGN's non-goal line now says switching tabs stays out (it would need `Target.activateTarget` or `Page.bringToFront`, both on the never list). `DECISIONS.md` records the decision. The rf1 fix wave corrected DESIGN, DECISIONS and INTENT: closing a tab in the middle of the chain does not cut it, because Chrome then reports the closed tab's opener as the opener of the tabs it opened (V350-1, `rf1-coder/repro-s4.txt`, confirmed in `r2-verifier/repro-branch.txt` S4, S4b, S4c).

## P12
Two typing checks failed in the parallel A2 run: the late-focus icon check (#164 V1) and the custom-select check (#164 RV1). Each logged a key-up for `e` on `latefield` or `latefield2` first. That key is the last key the preceding `type … "late"` command sent. `keys_in` counts keys from 300 ms before a command starts (`in_window`, `pad_ms=300`), so the likely cause is the previous command's trailing key-up landing inside the next command's window. This cause is inferred from the logged keys and has not been reproduced. Both checks passed in the default run and in the A2 rerun. The diff changes only ports and paths.

The new Gates rule asks for 3 repeats before a FAIL counts as a flake; this PR ran one rerun, as its task asked. No comment was posted on #340.
