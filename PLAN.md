# Agent-controlled browser — design & plan

Status: v4, 2026-12-02, after grill rounds 1–4. Rationale per decision: `DECISIONS.md`. Evidence: `TESTS.md`. Tells: `TELLS.md`.
Tags: **[TESTED]** ran here · **[SOURCE]** read in code · **[UNTESTED]**.

## Goal
Any shell-capable agent (Claude Code, Codex, OpenClaw, …) takes a free-form prompt and drives a real, visible Chrome
via an observe → act → verify loop, in parallel where pacing allows, without looking automated.

## Repo layout (to build)
```
AGENTS.md                 # generic entry: "use abx; read skills/browser/SKILL.md"
skills/browser/SKILL.md   # the operating manual (Agent Skills format: name + description frontmatter)
.claude/skills/browser -> ../../skills/browser   # symlink so Claude Code loads it [TESTED: symlinked skill dir is discovered + invoked]
abx/                      # uv project: CLI on patchright (Apache-2.0)
sites/<domain>.md         # per-site notes, read before / appended after
stealth-check/            # regression harness (exists)
TELLS.md TESTS.md DECISIONS.md
```

## Browser
- Google Chrome stable, **headful**, own dir `~/.agent-chrome` (persists across quits [TESTED]).
- Flags exactly: `--user-data-dir=~/.agent-chrome --remote-debugging-port=9222 --remote-debugging-address=127.0.0.1 --no-first-run --no-default-browser-check`.
  No blink flag [TESTED unnecessary]. Launched via `open -na`, never by a framework.
- Ensure-on-demand: abx launches it if the port isn't answering.
- One-time warm-up by user: secondary Google account, site logins, solve captchas.

## abx CLI
- Every call: `connect_over_cdp` (0.03 s [TESTED]) → act → disconnect. Pass `no_viewport`; never emulate UA/locale/tz/media (B7).
- Identity: `ABX_AGENT=<name>` → that agent's own window (created on first use; B5/B6). Lock per agent.
- Observe: `snapshot [--interactive] [--ref eN]` (a11y tree with `[eN]` refs), `text`, `screenshot`, `tabs`.
- Act: `open`, `click <ref|x,y>`, `type <ref> "..." | --secret op://…`, `press`, `select`, `scroll`, `hover`, `back`, `upload`, `batch`.
  Every action result = status + post-condition check (element state / navigation / `--expect-origin` guard, like
  Claude in Chrome [SOURCE]) + change line (url, title, dialog, new tab).
- Input: CDP Input only (C1), dispatched by abx's own loops — **never patchright locator actions or `mouse.move(steps)`**
  (they scroll programmatically and move in zero-delay straight lines [SOURCE], C9/C11). Ref → box → wheel-scroll into
  view (C7/C11) → Bezier path from the agent's persisted last pointer position (C10), 8–16 ms jittered steps, eased
  velocity (C9) → random point in box, hit-test must return the target, else refuse (D9 honeypots) → 40–140 ms hold (C4).
  Typing: click the field first (C12), then per-key down/dwell/up with log-normal flight (C5–C6).
- Snapshot marks elements that aren't visible (zero size, off-screen, opacity 0, covered) and abx refuses to act on them (D9).
- Pacing (shared state `~/.abx/pacing.json`, file-locked): per-domain min interval (default ~5 s/nav, log-normal, CV ≥ 0.3),
  multi-window caps per domain (defaults ≈ 6/min, 20/10 min, 60/h, 300/day for search-like actions), `Retry-After`
  honoured exactly (D12), dwell 2–6 s after load, one in-flight agent per domain, 2–4× slowdown persisted after challenge/429. abx *sleeps*
  to enforce; the agent never has to remember.
- Challenge detection (Turnstile/reCAPTCHA/hCaptcha iframes, known block pages, login walls) → exit code 3 + reason.
- 1Password: `op read` via desktop-app integration (Touch ID); value typed directly, redacted in logs/output.
- Logs: `~/.abx/runs/<run>/actions.jsonl`, screenshot on error/challenge.

## Skill (operating manual)
- Loop: read `sites/<domain>.md` → snapshot → pick action → act → read result/change line → re-snapshot when needed.
- Autonomy: browse/search/fill freely; **ask before** book/buy/send/post/delete/account changes.
- Never: curl/WebFetch/`fetch()` against the target site (B10), guessed URLs (D11), repeat identical queries (D10),
  scheduled runs at a fixed minute (D8), touching hidden elements (D9).
- Stuck: retry once, then ≤3 different strategies, then report what was tried. Never speed up on a challenge.
- Exit 3 → stop that subtask, tell the user in chat which window/what to solve, wait for "done".
- Parallel: orchestrator splits work by domain, spawns subagents with distinct `ABX_AGENT`; pacing enforces the rest.
- After finishing: append learnings to `sites/<domain>.md`; blocks → `TELLS.md` entry + test first.

## Build order
1. `abx` core: launch/attach, windows per agent, snapshot+refs, click/type/press/scroll, change line. Verify refs approach
   (patchright AI snapshot vs own numbering) [UNTESTED].
2. Extend stealth-check with TODO probes (C2–C4, C6–C7, C9–C12, B3, B6, B8, B9, A4, A7, A10, A11, D9 honeypots, header parity)
   and run against abx → all green. Coverage map vs the bot-protection design doc: `TELLS.md` end.
3. Pacing engine + challenge detection + logs.
4. SKILL.md + AGENTS.md; user warm-up of `~/.agent-chrome`.
5. Real-site trials (Turnstile/Akamai/DataDome demos, CreepJS, browserscan, user's sites incl. tee times); record in TESTS.md.
6. 1Password `--secret`.

## Known unknowns
- Real anti-bot vendors not yet tested (only our local probe).
- Whether focus emulation (B6) or CDP-dispatched event properties (C8) are detected in the wild.
- Chrome 136+ default-dir port restriction (moot: we use our own dir).
