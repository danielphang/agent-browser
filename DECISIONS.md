# Design decisions (grill log)

Each entry: decision · why · evidence. Newest last.

## Round 0 (pre-grill)
- **Headful only.** Why: headless=new still exposes `HeadlessChrome` in UA [TESTED, TESTS.md]; human captcha handoff needs a window.
- **Dedicated user-data-dir `~/.agent-chrome`**, separate from the daily Chrome dir. Why: one Chrome process per user-data-dir;
  state persists on disk across quits [TESTED: Cookies/History/Local Storage present in test profile]; Chrome 136+
  refuses the debug port on the default dir [SOURCE: https://developer.chrome.com/blog/remote-debugging-port
  (Chrome's announcement); its refusal message "DevTools remote debugging requires a non-default data directory" is
  in the installed binary (evidence/issues/23-cite-chrome136-source/); never run against the real profile, by design].
- **No `--disable-blink-features=AutomationControlled`.** Why: webdriver already false without it [TESTED].
- **Driver: patchright `connect_over_cdp`.** Why: 0 CDP-probe hits; agent-browser 6/9 [TESTED].

## Round 1 (2026-12-01)
- **Pacing: adaptive per-domain.** Default dwell 2–6 s, ~1 nav / 5 s / domain, jittered; 2–4× slow-down after challenge/429,
  remembered across runs. Overridable per site.
- **Autonomy: read-only free; confirm before commits** (book, buy, send, post, delete, account changes). 1Password logins allowed without asking.
- **Concurrency: parallel** — one conversation orchestrating multiple subagents, because pacing is the bottleneck.
  Implies: tab/window ownership per agent, pacing state shared per domain (parallel across domains, serial within).
  Open risk: tell B5 (input into hidden/unfocused tabs) — needs a test before choosing tabs vs windows.
- **Action results: mirror Claude in Chrome** [SOURCE: extension v1.0.109 bundle]: short status + automatic post-condition
  checks (element state, navigation, origin guard) + `batch`; explicit `snapshot`/`screenshot` to observe. Add cheap
  change summary (url/title/dialog/new tab) to every action result. (Pending user confirmation.)

## Round 2 (2026-12-01)
- **Action results: mirror Claude in Chrome + change line** (url/title/dialog/new tab). Confirmed.
- **Perception: a11y-tree refs primary, screenshot on demand**, coordinate click fallback. abx maps ref → humanized mouse path to a random point inside the element box.
- **Parallel layout: test B5 first** (windows vs tabs+focus-emulation vs foreground turn-taking), pick what passes.
- **1Password: `op` CLI via desktop-app integration (Touch ID).** abx resolves `op://` refs internally; secrets never printed to the agent.

## B5 test result (2026-12-01)
- Tested 5 layouts (bg tab, turn-taking tabs, tabs+explicit focus emulation, overlapping windows, tiled windows): 0 inputs
  arrived while hidden/unfocused [TESTED, stealth-check/t_b5.py]. Cause: patchright sends `Emulation.setFocusEmulationEnabled`
  on every main frame unless `focusControl` is set [SOURCE: patchright driver coreBundle.js]. Side effect = new tell B6.
- **Decision: one Chrome window per parallel agent** (its tab is genuinely visible) + keep patchright's focus emulation;
  never two concurrent tabs on the same site.

## Round 3 (2026-12-02)
- **Handoff: chat message only.** abx exits 3 on captcha/login wall/2FA; agent stops that subtask and asks in the conversation; user replies "done". Other subagents continue.
- **Lifecycle: ensure-on-demand.** abx launches `~/.agent-chrome` with our flags if the port isn't answering, else attaches. No LaunchAgent.
- **Google account: yes, a secondary account** signed into the agent profile (reCAPTCHA trust, limited blast radius).
- **Run logs: action log + screenshots on error** in `~/.abx/runs/<run>/` (JSONL: command, timing, result, domain; secrets redacted).

## Round 4 (2026-12-02)
- **Persistence: 3 strategies, then report.** Retry once, then ≤3 different approaches (other ref, screenshot+coords, alternate site path); never speed up/retry harder on a challenge (D7).
- **Site notes in repo:** `sites/<domain>.md`, read before first action on a domain, appended after. Doubles as blocks/tells knowledge base.
- **Parallelism: orchestrator decides window count**, bounded by pacing (shared per-domain state; never two concurrent agents on one domain).
- **Harness target day one: generic** — `AGENTS.md` paragraph + `skills/browser/SKILL.md` + `abx` on PATH. Any shell-capable agent.

## No focus stealing (2026-12-02) [TESTED, see TESTS.md]
- With Chrome already running, abx never steals focus provided it: creates agent windows only via
  `Target.createTarget {newWindow:true, focus:false}`; never calls `ctx.new_page()` or `bring_to_front()`. Enforced in code + regression test.
- Launch always steals focus (all 3 methods). Mitigation: record frontmost app before launch, re-activate it once Chrome's
  port answers (brief flicker, [TESTED #4]: test Chrome frontmost ~0.4–0.5 s early in launch, then the recorded app is
  back ~3.3 s before `abx open` returns; `evidence/issues/4-prove-focus-restore/r1-coder/`). Launch happens once per Chrome session, so this is rare. Alternative if it bothers
  you: start `~/.agent-chrome` at login.
- Known gaps [TESTED #4, `evidence/issues/4-prove-focus-restore/r1-verifier/`]: a `target=_blank` click activates
  Chrome (Chrome itself does it) for ~2.4 s; abx restores the previous app before returning. A tab the page opens after
  the command returned (late `window.open`) leaves the agent Chrome in front until the user switches away; abx does not
  take the front back. Round 2 tried to (re-activate the app recorded when the previous command ended) and round 3
  removed it: abx cannot tell a stale record from a user who went to the agent window on purpose (e.g. exit-3 login
  hand-off), and activating the recorded app there pulls the user out of the window they are typing in
  (`evidence/issues/4-prove-focus-restore/r2-verifier/repro-paths.txt` P1). abx moves focus only inside the command
  that caused the change. The round-2 unit test was rewritten to assert the opposite (late tab adopted, no app
  activated); it fails on the round-2 code (`.../r3-coder/red-new-test-on-r2-code.txt`).

## Coverage against the bot-protection server design (2026-12-02)
- Mapped every rule in the user's "Research Bot Protection Server: Design" doc to a tell (`TELLS.md`, coverage table).
  Layers 1–2 and most of layer 3 pass intrinsically (real Chrome, own Mac, home IP, no emulation).
- **abx does its own input dispatch; no patchright locator actions or `mouse.move(steps)`.** Why [SOURCE: patchright
  coreBundle.js]: locator click/hover/fill call `DOM.scrollIntoViewIfNeeded` (programmatic scroll, C11); `mouse.move`
  interpolates a straight line with no delay (C9); the mouse position restarts at (0,0) on every connection (C10), and abx
  reconnects per command. Patchright stays for connection, isolated-world evaluate and the a11y snapshot.
- **Honeypot guard (D9):** abx refuses to act on elements that aren't visible or aren't the hit-test target — the doc's
  honeypot rule is a hard override to block.
- **Pacing gains multi-window caps and `Retry-After`** (D1, D12), and gap jitter must have CV ≥ 0.3 (the doc flags < 0.05).
- Open, needs a test: whether `Page.navigate` sends different `Sec-Fetch-*`/`Referer` than a typed URL (B8).

## Skill packaging (2026-12-03)
- Skill lives at `skills/browser/SKILL.md` (harness-neutral); `.claude/skills/browser` is a relative symlink to it.
  [TESTED: Claude Code 2.1.334, `claude -p` in a scratch dir with a symlinked `.claude/skills/<name>` listed the skill and
  invoked it.] Other harnesses reach it through `AGENTS.md`.

## Build workflow (2026-12-03)
- Stages, separate agents, evidence rules: `WORKFLOW.md`. Tests before code (test-writer ≠ coder); acceptance by a
  naive agent that only reads SKILL.md; every pass cites raw files in `evidence/`; loops capped at 3 rounds; real site
  hit only in acceptance (≤ 2 runs). Final user report: `REPORT.md`.
- abx uses raw CDP, not patchright (spike `evidence/00-spike/`): refs = backendDOMNodeId, survive reconnect; removes
  patchright's focus emulation, programmatic scroll, (0,0) mouse origin and zero-delay moves (C9–C11).

## Scheduled runs (D8) are handled by skill guidance (2026-12-03, #18)
- `skills/browser/SKILL.md` "Recurring checks": jitter start by minutes, ≥ 15–30 min per site, back off when nothing
  changes, pause overnight unless asked, stop when the goal is met. README's example drops the fixed `/loop 30m`.
- abx does not (yet) warn or refuse when a domain's runs look periodic: it would need cross-run per-domain history and
  thresholds (warn vs refuse) — a separate design decision, filed as #28.

## Non-ASCII typing (2026-12-04, #10)
- `abx type` accepts any printable character; tab, newline, control and format characters (ZWJ) are still a usage
  error (exit 2). Still only `Input.dispatchKeyEvent` (no new CDP method; `Input.insertText` stays forbidden, C5).
- Event shape [TESTED: spike `evidence/issues/10-type-non-ascii/r1-coder/spike-variants.txt`, Chrome 158]: one
  keyDown carrying `text` + keyUp per character. An accented Latin letter is its base letter's key (`é` → `KeyE`/69,
  `Ñ` with Shift); anything else (東, 😀, €, ß) has `code ""`, keyCode 0. Chrome then fires keydown → keypress →
  beforeinput/input `insertText` → keyup, all trusted.
- Rejected: faking an IME key (`key: "Process"`, keyCode 229) — Chrome also fires a `keypress` for it, which a real IME
  never does; a dead-key sequence (`Dead` then the letter) — on macOS real dead keys go through composition events,
  which `dispatchKeyEvent` cannot produce, so it would add events without matching reality. Accepted residual: no
  composition events for CJK (TELLS C15).
- The old unit test `test_chars_outside_table_raise` (é/€/😀 must raise) encoded the contract this issue changes; it
  is replaced by `test_unprintable_chars_raise` plus positive tests for those characters.

## HTTP 429/503 backoff without reading Retry-After (2026-12-04, #13)
- After an act that loaded a new document, abx reads `performance.getEntriesByType('navigation')[0].responseStatus`
  in its isolated world (no new CDP method; spike `evidence/issues/13-retry-after-backoff/r1-coder/spike.txt`).
  429/503 hold the domain in `pacing.json`; the next act there waits (announced on stderr before the sleep).
- `Retry-After` is not exposed to page JS for the document. Reading it would need `Network.enable` (forbidden, B1) or a
  second request for the URL — which is the early retry D12 warns about. So: a conservative backoff instead, 120 s ×
  2^(n−1) for the n-th consecutive 429/503 on the domain, capped at 30 min, +0–20 % jitter; any other status resets n.
  Residual (TELLS D12 "partial"): a server asking for more than that is still retried early, once per doubling.
- A challenge page (often served as 403/503) is handled by the challenge handoff, not the backoff: the user is solving
  it, and holding the domain for 2 min after would only stall the agent.
- localhost/127.0.0.1 and `ABX_PACE=0` still never wait (same rule as pacing).
- Merged with review round 3's two should-fix findings deferred (loop cap reached; burn-down gatekeeper, without the
  user): R3-1, the act's own domain (e.g. a search page) gets its own 429 streak when a click from it lands on a 429
  site, so it is held longer than the landed site (up to 30 min) and the printed wait can be the act domain's; R3-2,
  CONTRACT.md / DESIGN-abx.md still describe `Pacer.response` before the R2-1 fix. Both err toward waiting longer,
  never toward an early retry (the stealth direction D12 cares about). Filed as #78 and fixed there (section below); evidence
  `evidence/issues/13-retry-after-backoff/r3-review/` (click-holds-origin-repro.txt, doc-drift.txt).

## A cross-site 429 counts only against the site that answered (2026-12-04, #78)
- Resolves #13's deferred R3-1/R3-2. `Pacer.response(domain, status, landed_domain)` keeps a 429/503 streak only for
  the landed domain; the act's domain (the `open` URL before a redirect, or the page a click was on) is held until at
  least the landed domain's slot, never longer by itself. R2-1's purpose is kept (a retry of the same `open` paces the
  act domain, so it must not reach the 429 server early); what is dropped is the act domain's own escalating streak,
  which held a search page up to 30 min although it never rate-limited, and printed its wait for the landed site.
- Narrowed in fix wave rf1 (r1-verifier V1, blocking under rule a): the act domain still counts its own streak when
  the act was `open`, since `open` asked that domain for the URL and every retry asks it again. Without this, an
  origin that redirects to a different host on each request, each answering 429, was held only ~2 min per try and
  never escalated (main: 128/271/531/971 s). Only cross-site clicks/keys (acts paced on the current page's domain)
  drop the act domain's streak, which is the #13 R3-1 case. `Pacer.response` gained `opened`; `check_status` passes
  `args.command == "open"`. Evidence: `evidence/issues/78-cross-site-429-hold/r1-verifier/main-vs-branch-edge.txt`,
  `rf1-coder/` (red.txt, unit.txt, edge-e3-after.txt). Undo: drop `opened` (back to the r1 behaviour).
- A normal status on the landed domain ends only the landed domain's streak (it says nothing about the act domain),
  and also the opened domain's after `open` (it answered, with a redirect, not a 429).
- R3-3/R2-2: status 0 means no status was read (a timed-out read, a file: page); it no longer ends a streak, so the
  next real 429 still doubles. Errs toward waiting.
- Behaviour change in a corner: a click from a paced domain that lands on localhost/127.0.0.1 answering 429 no longer
  holds the paced domain (the server that answered is exempt from pacing). After `open` (rf1) the opened domain is
  counted and held as before. Not reachable on a real site.
- R2V2 (back onto a bfcache'd 429 counts again) stays as is: skipping `back_forward` loads would also skip a real
  refetch, i.e. an early retry (`evidence/issues/13-retry-after-backoff/r3-coder/verdict.json`).
- Test change, made in the tests commit ac68070 and flagged for the verifier's ruling: two #13 tests
  (`test_429_after_unreadable_url_holds_the_site_not_empty`, `test_429_after_a_redirect_holds_the_act_domain_and_the_landed_one`)
  asserted the act domain's own streak, the R3-1 behaviour this issue removes. They now assert only the landed
  domain's streak, plus that the act domain is held at least as long; R2-1's hold assertion is unchanged.
  Evidence: `evidence/issues/78-cross-site-429-hold/r1-coder/` (red.txt, unit.txt, tests-diff.txt,
  click-holds-origin-after.txt). Undo: revert the PR.
- Verifier ruling on that test change (r1-verifier, 2026-12-04): **accepted.** The tests commit removes exactly two
  lines, both `assert st["backoff"] == {…}` lines that required the act domain's own streak (`ok.test: 1`,
  `a.test: 1`), which is the R3-1 behaviour #78 removes. Each is replaced by the landed-only streak assertion; the
  first test gains an assertion that `ok.test` is held at least as long as `busy.test`, and the second keeps its
  unchanged R2-1 hold assertion (both domains held ≥ 119 s), so the no-early-retry guarantee is still tested. No test
  line changed after the tests commit (only the CONTRACT.md doc row). Evidence:
  `evidence/issues/78-cross-site-429-hold/r1-verifier/tests-diff.txt`, `red-tests-commit.txt`, `unit.txt`.

## Named profiles (2026-12-04, #19)
- `$ABX_HOME/profiles.json` maps a name to `{"dir", "port"}`; `abx --profile NAME` (wins) or `ABX_PROFILE_NAME`.
  The agent name defaults to the profile name, so a profile's window state never collides with another Chrome's
  (the walkthrough needed ABX_PROFILE + ABX_PORT + ABX_AGENT set together). Hand-edited file; no `profiles` command.
- An `ABX_PORT`/`ABX_PROFILE` that contradicts the named entry is a usage error (exit 2), not a silent override.
- Mismatch is a **warning**, not an error (as the issue asks): the Chrome on the port may have been started by hand
  on purpose. The running profile is read from the process command line (`ps -ww -o command= -p <pid of the
  listener>`), outside the browser: no CDP method (`Browser.getBrowserCommandLine` answers only "if, and only if
  --enable-automation is on the commandline" per the CDP protocol docs, itself a tell), so no new tell. A pid that
  cannot be read gives no warning.
- The everyday Chrome's data dir (`~/Library/Application Support/Google/Chrome`, or a dir inside it) is refused
  wherever it comes from (exit 2, Chrome untouched), on top of Chrome 136+ refusing the debugging port there.
- Evidence: `evidence/issues/19-named-profiles/r1-coder/` (unit.txt, live-profiles.txt: two profiles side by side).
