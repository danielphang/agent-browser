---
name: browser
description: Browse the web in the user's real, visible Chrome (the agent window, with the user's logins) using the `abx` CLI. Use this for ANY task that needs a website - looking something up on a site, reading a page, searching, filling in forms, checking availability/prices/bookings, logging in with the user's existing session - instead of curl, WebFetch or fetch(). Built to avoid automation tells; gives focus back to the user after each command.
---

# browser: drive the agent Chrome with `abx`

`abx` drives a dedicated, visible Chrome window, the agent window, the way a person would: real mouse paths, real key
presses, wheel scrolling and human pacing. After each command it gives keyboard focus back to the user. You read the
page with `snapshot` (an outline with refs) and `text`, and act with `click`, `type`, `press` and the other commands
below.

## Setup

abx runs on macOS only. If it prints `error: abx supports macOS only`, stop and tell the user that this machine can't
use the browser skill. Don't try to drive Chrome another way.

- If `command -v abx` finds it, run `abx …`. Otherwise run `uv run --project "<root>/abx" abx …`, where `<root>` is
  what `realpath "<this skill's directory>/../.."` prints. Use `realpath`: this skill is often loaded through the
  `.claude/skills/browser` link, and two levels above the link is `.claude/`. The examples below write `abx`.
- The first command starts the agent Chrome if it isn't running (profile `~/.agent-chrome`, port 9222). Don't start,
  quit or reconfigure Chrome yourself. On `error: port N is in use by another program …` or
  `error: Chrome pid P already runs profile …`, abx started nothing: give the user that line and stop. If line 2 is
  `warning: the Chrome on port N runs profile X, not Y`, you are in the wrong Chrome: stop and tell the user.
- Run one abx command per shell call, and read its output before the next one. Give act commands a 10-minute
  timeout (`timeout: 600000` on the Bash tool): pacing can make an act sleep up to 9 minutes.

## The loop: observe, act, verify

1. `abx open <url>`, only for the start URL the user gave you. Never guess URLs.
2. `abx snapshot`: read the outline and pick the element's ref (`e123`).
3. Act on that ref: `abx click e123`, `abx type e45 "text"`, `abx press Enter`.
4. Verify: read the act's output (`url=… title=…`, `new tab: …`), then run `abx snapshot` or `abx text` again.
   A ref names an element of the page your snapshot read. Once a new page loads in the tab, or in the iframe the ref
   is in, abx refuses the ref (`error: stale ref, run snapshot`): take a new snapshot after every navigation.
5. Repeat. On a page that renders after load (booking widgets, search results, "Loading…"), run
   `abx wait --text "<something you expect>"` or `abx wait --gone "Loading…"` before the snapshot.

```
$ abx open https://example.com/
ok
url=https://example.com/ title=Example Domain
$ abx snapshot
ok
https://example.com/ · Example Domain
- heading "Example Domain" [e7]
- StaticText "This domain is for use in illustrative examples in documents." [e9]
- link "More information..." [e12] -> https://www.iana.org/domains/example
$ abx click e12
ok
url=https://www.iana.org/help/example-domains title=Example Domains
```

## Common page patterns

- **Date fields:** first try typing into the date textbox, `abx type <ref> "MM/DD/YYYY" --clear`, then
  `abx press Enter`, before you open a calendar widget. On a native date or time field, `type` on the field's ref
  starts at its first part: type every part in the order the field shows them, with a `/`, `:`, `,` or space between
  parts (`"02/16/2029 10:30 AM"`). Check the value with `snapshot --all`.
- **Long or lazy-loaded lists:** `text` returns only what is rendered so far. `abx scroll down 20000`, run `text`
  again, and repeat until the number of results stops changing.

## Output and exit codes

Line 1 of stdout is `ok` or `error: <reason>`. Every act command (`open click hover drag type select press scroll upload back`) ends with `url=<url> title=<title>`. Other lines you will see:

- `new tab: <url>`: the page opened a tab and abx switched to it. Later commands act there.
- `closed tab: <url>`: the tab you were in closed. You are back in the tab that opened it.
- `dialog: confirm "<text>" -> dismissed`: an act opened a JS dialog and abx answered Cancel. To answer OK, repeat
  the act with `--dialog accept`. OK on "Delete …?" or "Confirm purchase?" is a commit: see Autonomy.
- `settle: timeout` or `settle: cycling text (…)`: the page kept changing. Take a snapshot anyway and check it.
- `url=? (page still loading; run snapshot)`: the action happened. Don't repeat it; take a snapshot.
- `download: <file> (completed)`: Chrome saved a file in the agent Chrome's download folder (`~/Downloads` unless the
  user changed it). Tell the user, and don't repeat the act: each repeat saves another copy.
- `site notes: <path>`: read that file before going on.
- `screenshot: <path>`: abx saved a screenshot of the error. Look at it.
- `paced: waiting 4.2s` on stderr: normal pacing. Don't work around it.

| exit | meaning | what you do |
|---|---|---|
| 0 | ok | continue |
| 1 | the action failed (`error: …`) | read the reason, see "When stuck" |
| 2 | usage error (bad arguments, unknown key, text that can't be typed); Chrome untouched | fix the command |
| 3 | challenge or block page (captcha, "Just a moment...", "Access denied"), `error: page not responding (JS dialog open, or page hung)`, or a page that asks "Leave site?" | **stop and ask the user** (Rules) |

## Commands

Observe (never paced):

- `abx snapshot [--all] [--max N] [--find TEXT]`: the page outline, one line per element,
  `- <role> "<name>" = "<value>" (<states>) [eN]`, indented by nesting; links add `-> <url>`. `--find` prints only
  the lines that contain the text, with their parents. A modal dialog comes first, above a
  `--- (dialog open: the rest of the page is behind it) ---` line: deal with it before the page behind it. Content
  inside an iframe sits under its `- iframe` line, with refs like `f2e5` that work like `eN`. Output is capped at
  12000 characters (`--max` to change); a final `… truncated` line says so.
- `abx text [eN] [--max N]`: the visible text of the page, or of one element (default cap 20000 characters). Read
  results and tables with it.
- `abx screenshot [path]`: a PNG of the viewport. Look at it when the outline is unclear.
- `abx wait --text "<s>"` or `--gone "<s>"` `[--timeout S]`: wait until the page shows the text, or until it has
  gone (default 15 s). `abx wait --ref eN --state enabled` waits for a `(disabled)` button; the other states are
  `disabled`, `expanded`, `collapsed`, `checked` and `unchecked`.

Act (paced per site; the pointer moves like a hand, so each takes a moment):

- `abx open <url>`: load the URL in this agent's tab. The URL needs its scheme (`https://`).
- `abx click <eN>`: click an element of the latest snapshot. abx refuses an element a person couldn't click:
  `not clickable (hidden)`, `(covered by …)`, `(off-screen)`, `(disabled)` and others. `abx click <x>,<y>` clicks a
  viewport point read off a screenshot, only for things the outline can't name.
- `abx hover <eN>`: move the pointer onto the element and leave it there.
- `abx drag <eN> --to <eM>` or `abx drag <eN> --by <dx> <dy>`: press, move with the button held, and release.
- `abx type <eN> "<text>" [--clear] [--settle]`: click the field and type the text key by key, after what the field
  holds; `--clear` replaces it. Typing doesn't submit: press Enter or click the submit button. `--settle` waits after
  the last key until the page stops changing, so the next snapshot shows its suggestions.
- `abx select <eN> "<option>"`: choose an option of a native `<select>` (a `combobox` line with `option` lines).
- `abx press <key>`: `Enter`, `Tab`, `Escape`, an arrow, `PageDown`, one printable character, or a chord
  (`Shift+Tab`, `Meta+k`).
- `abx scroll <down|up> [px]`: wheel-scroll the page (default 600 px).
- `abx back`: go to the previous page in this tab. In a tab a link opened, with no page before it, `back` closes
  the tab and returns to the tab that opened it.
- `abx upload <eN> <file>...`: choose files for a file input, or for the button the page uses to open one.

## When the page needs more

Read the file for the case in front of you; the paths are relative to this skill's directory.

- A date field that refuses typing or is covered by its own button, or a calendar that opens when you click a date:
  `references/dates.md`.
- A box that suggests matches as you type, a dropdown the page builds itself, a slider, a form in steps, or settings
  with a Save button: `references/forms.md`.
- `not clickable (covered by …)`, a menu that opens on mouseover, a list in its own pane or an iframe, or a grid
  line with `(rows 1-30 of 500)`: `references/pages.md`.
- An output line or error this file doesn't explain, a JS dialog, "Leave site?", or a tab that closed or crashed:
  `references/output.md`.
- A command refused something, or you need one of its options or limits: `references/commands.md`.
- A `paced:` wait or refusal, HTTP 429 or 503, checking a site on a schedule, several agents at once, or
  environment variables: `references/pacing.md`.

## Rules

- **Autonomy.** Browse, search, read, fill search forms and pick dates freely. **Ask the user before anything that
  commits**: book, reserve, buy, pay, add to cart, send, post, submit an application, delete, or change an account
  (password, email, settings). Never enter personal data or create accounts unless the user told you to.
- **Only through abx.** Never use curl, WebFetch, `fetch()`, wget or any HTTP client against the site you are
  browsing: it looks like a bot and can get the user's real account blocked. Reading unrelated docs is fine.
- **Click links, don't `open` them.** Navigate by clicking what the page shows. `open` only a URL the user gave you,
  or a list page `back` could not return to: each `open` looks like a typed URL with no `Referer`.
- **Don't repeat identical queries.** If a search or click didn't give what you wanted, change something (other
  words, another element) before you run it again.
- **Never touch hidden elements.** On `not clickable (hidden)` or `(off-screen)`, the page may have changed: take a
  fresh `snapshot` and retry once with the new ref. If it is still hidden or off-screen, treat it as a trap for bots.
  Don't reach it another way (coordinates, keyboard, scrolling tricks); look for the visible control that does the
  same thing.
- **Exit 3 = stop.** On a challenge (captcha, "checking your browser", access denied), stop and tell the user exactly
  what the output says, for example `Please solve the check in the "main" Chrome window, then tell me to continue.`
  Wait for their reply, then `abx snapshot` and carry on. Never try to solve or bypass it yourself. On
  `page not responding`, the page usually showed an alert or confirm box on its own: ask the user to close it in the
  agent window, then `abx snapshot`. The click before it did happen; don't repeat it. On "Leave site?", leaving
  drops what the page holds: ask the user, and only if they say leave, repeat the act with `--dialog accept`.
- **When stuck:** retry the same step once, after a fresh `snapshot`. Then try at most 3 *different* strategies:
  another element, `wait --text` then a snapshot, `text` or `screenshot` to understand the page, or the keyboard
  (click the field, then `press Tab`, `ArrowDown` or `Enter`). Still stuck: stop and report what you tried and what
  you saw, with the last screenshot path.

## Site notes

Notes live in `sites/<host>.md` next to this file, one file per host, where `<host>` is the URL's host name without
a leading `www.`: `https://www.baylandsgolflinks.com/x` has `sites/baylandsgolflinks.com.md`. Before working on a
site, read the file for each host you visit, if it exists; reading these is always allowed. After the task, append
to (or create) one file per host the task touched: where the useful links are, which widgets need `wait --text`,
quirks, and what failed. Keep it short and factual.
