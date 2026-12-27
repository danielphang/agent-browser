# abx — design (v2.4, 2026-12-03; reviews: evidence/01-design-review-r1/, r2/)

Scope of this build: the `abx` CLI + the `browser` skill, enough to run a real free-form task end to end
(acceptance: "open baylandsgolflinks.com, find the book-a-tee-time link, report tomorrow's tee times").
Later steps (1Password, batch, full stealth probe suite) are out of scope unless the acceptance task needs them.
Tags: [TESTED] ran here · [SOURCE] read in code · [UNTESTED].
Platform: macOS only (`open -na`, `lsappinfo`, `lsof`, JXA in `chrome.py`); `cli.main` refuses other OSes with exit 1
before touching Chrome. Linux/Windows would need per-OS launch and focus restore (e.g. xdotool/wmctrl) — issue #24.

## Key decision: raw CDP, no patchright
Spike 2026-12-03 (`scratchpad/spike_ax.py`, against the stealth-check page) [TESTED]:
- `Accessibility.getFullAXTree` (no `.enable`) returns roles/names + `backendDOMNodeId` in 6 ms for a small page.
- A `backendDOMNodeId` stays valid across disconnect/reconnect: `DOM.getContentQuads({backendNodeId})` worked after reconnect.
- `Page.createIsolatedWorld` + `DOM.resolveNode` + `Runtime.callFunctionOn` (no `Runtime.enable`) ran a hit-test.
- `Input.dispatchMouseEvent` / `dispatchKeyEvent` → trusted events; probe: webdriver=false, cdpNow/cdpEver=false.
Consequences:
- **Refs are `e<backendDOMNodeId>`**: stateless, no refs file. After navigation they go stale → abx says "stale ref, run snapshot".
  Backend ids are numbered per renderer process (from 1 in a new one), so a ref is bound to the document the snapshot
  read, never to its URL (#282).
- Every CDP method abx sends is in our ~100-line client, so the tells audit is a grep. patchright's hidden behaviours
  (focus emulation on every frame, programmatic scroll, (0,0) mouse origin, zero-delay moves — TELLS C9–C11) disappear.
- Dependency: `websockets` only (15 or later: its `connect` takes `proxy=`, #281).
- **CDP allowlist** (unit test: every `"Domain.method"` string in `abx/` must be in this list; nothing else):
  `Target.getTargets`, `Target.createTarget` (always `focus:false`), `Target.attachToTarget` (flatten),
  `Accessibility.getFullAXTree`, `DOM.getContentQuads`, `DOM.getNodeForLocation` (hit test, v2.3), `DOM.resolveNode`, `Page.createIsolatedWorld`, `Page.navigate`,
  `Page.getNavigationHistory`, `Page.navigateToHistoryEntry`, `Page.captureScreenshot`, `Page.getLayoutMetrics`,
  `Runtime.callFunctionOn`, `Runtime.evaluate` (only with `contextId` of our isolated world), `Input.dispatchMouseEvent`,
  `Input.dispatchKeyEvent`, `Emulation.setFocusEmulationEnabled`, `Page.close` (only `back` in an adopted tab with no
  previous page, #106), `DOM.describeNode` (an `<iframe>`'s frameId, #9; a date or time input's parts, #283; a range input's thumb, #346; a text field's text area, #412), `Page.enable` +
  `Page.handleJavaScriptDialog` (act commands only, #11; listens for the `Page.javascriptDialogOpening` event); for `upload` only (#8,
  DECISIONS D-8): `Page.setInterceptFileChooserDialog`, `DOM.setFileInputFiles` (+ the event `Page.fileChooserOpened`).
  Events read only, no command (#290): `Page.downloadWillBegin`, `Page.downloadProgress`. `Page.getFrameTree`: the
  page's main frame id, read only after Chrome refused the one abx had (#233, below).
  Never: `Runtime.enable`, `Console/Log/Network/Fetch.*`, `DOM.scrollIntoViewIfNeeded`, `Input.insertText`,
  `Input.synthesize*`, `Page.addScriptToEvaluateOnNewDocument`, `Runtime.addBinding`, `Target.activateTarget`, `Page.bringToFront`,
  `Target.closeTarget` (closes without the page's `beforeunload`, unlike a person's close: #106 V106-1).
- The main frame's `frameId` is its `targetId` [TESTED in spike] until Chrome shows a page it prerendered in the tab
  (`<script type="speculationrules">`, then a click on the link). The tab keeps its target id, and its main frame
  keeps the prerendered page's id, also across later `open`s; a `back` to a page loaded in the tab brings the target
  id back [TESTED, #233]. Chrome then makes no isolated world for the old id (`No frame for given id found`), so
  `Tab._world` reads the main frame's id with `Page.getFrameTree` and asks again; `Tab.frame_id` holds it for the
  command, and hit tests compare with it. Chrome prerenders only for a tab with no DevTools session
  (`PrerenderingDisabledByDevTools`), so only a page that loads between abx commands is prerendered.
  Isolated world name is fixed (`abx`).

## Layout
```
abx/                       uv project; console script `abx`
  pyproject.toml
  abx/cdp.py               minimal CDP client: browser ws (`max_size=None`), send() with timeout (default 15 s), session
                           attach; event handlers that run while a call waits (JS dialogs, #11); `event()` returns an
                           event already read or waits for the next (file chooser, #8)
  abx/chrome.py            ensure Chrome is up (launch only if nothing listens, restore frontmost app), agent target lookup/creation
  abx/page.py              snapshot, text, screenshot, quads, isolated-world eval, hit/visibility check, load wait
  abx/human.py             pure functions: mouse path, key timings, scroll steps (unit-tested, no I/O)
  abx/pace.py              per-domain pacing state with file lock; challenge multiplier
  abx/cli.py               argparse commands, output formatting, exit codes, action log
  tests/                   pytest unit tests (pure parts + forbidden-method grep)
skills/browser/SKILL.md    the operating manual
.claude/skills/browser ->  ../../skills/browser   (relative symlink) [TESTED works in Claude Code]
AGENTS.md                  generic pointer for other harnesses
stealth-check/t_abx.py     integration test: abx against the probe page on a throwaway Chrome
```

## Configuration (env)
`ABX_PORT` (9222) · `ABX_PROFILE` (`~/.agent-chrome`) · `ABX_AGENT` (`main`) · `ABX_HOME` (`~/.abx`) · `ABX_PACE` (`1`; `0` disables
sleeping, for tests) · `ABX_MAX_WAIT` (`540`; longest pacing wait an act sleeps, see Pacing). Pacing is also skipped
for 127.0.0.1/localhost.
A non-numeric `ABX_PORT`, an empty `ABX_PROFILE`, or a dir equal to/inside the default Chrome data dir → exit 2
before Chrome is touched (`cli.profile_settings`). There the dir is made absolute against abx's cwd, so the guard
and Chrome (which `open` starts in `/`) see one dir.
After `ensure`, `chrome.user_data_dir(port)` reads the listening Chrome's `--user-data-dir` with `ps`; a dir other
than `ABX_PROFILE` (default `~/.agent-chrome`, also when only `ABX_PORT` is set) adds a `warning:` line
(`Run.check_profile`). Google Chrome without the flag runs the default data dir. Any other listener without it (an
ssh tunnel or port forward to a Chrome elsewhere, another Chrome build) has an unknown dir and adds no line.

## Chrome lifecycle (chrome.py)
- The probe and the websocket go to `127.0.0.1:<port>` directly, never through a proxy named in the environment
  (`http_proxy`, `https_proxy`) or by macOS (#281).
- Port answers `/json/version` → attach. Any other answer (an HTTP error, HTML, JSON without a `webSocketDebuggerUrl`
  string, a non-HTTP banner) → `error: port N is in use by another program (pid P: <command>)` at
  once. No answer (nothing within 1 s, or any connection error but a refusal: macOS resets connections to a full
  listen queue) → keep polling, never launch (a second launch only opens a window in a Chrome that is slow to
  answer). A refused connection means nothing listens: if `<profile>/SingletonLock` (→ `<host>-<pid>`) names a live
  process whose command line has this `--user-data-dir` → `error: Chrome pid P already runs profile X but does not
  answer on port N` (a launch would be forwarded to it) (#177). Else launch: record the frontmost app's pid and
  bundle id (`lsappinfo front` → `lsappinfo info -only pid -only bundleid`), run `open -na "Google Chrome" --args
  --user-data-dir=<profile dir> --remote-debugging-port=$ABX_PORT --remote-debugging-address=127.0.0.1
  --no-first-run --no-default-browser-check`, poll the port (≤15 s from the first probe), then for 2 s give the
  front back to the recorded app whenever our Chrome has taken it (`restore_front`: `open -b <bundleid>`, or by pid
  through JXA when that app is another Chrome) [TESTED #4: brief flicker; DECISIONS.md "No focus stealing"]. Exact
  flags; nothing else (A1, A6).
- Agent target: `$ABX_HOME/agents/<agent>.json = {"targetId": ..., "opener": ..., "url": ...}`. `opener` and `url` are
  Chrome's `openerId` and `url` for the target when abx made it current (`Run.switch_to`), and `url` is refreshed at
  the end of each command from the URL it read. If the target is gone and `opener` is an open page (#146: its page
  closed it, the user did, or it closed after `back`'s "Leave site?" hand-off), print `closed tab: <url>` and continue
  in the opener, recording the opener's own `openerId`, so a chain of tabs closes back one by one. If missing, or the
  target and its opener are both gone, create with
  `Target.createTarget {url:"about:blank", newWindow:true, focus:false}` [TESTED no focus steal].
- Closed tab during a command (#146): Chrome answers every call on a closed target's session with error -32001
  ("Session with given id not found.") after `Target.detachedFromTarget`
  (`evidence/issues/146-closed-tab-opener/r1-coder/repro-main.txt`, spike). `Tab.send` raises `TabClosed` (not a
  `CDPError`) for that code on the page's own session; an out-of-process frame's session going away stays a
  `CDPError`. `TabClosed` skips `Tab.read`'s ride-out-a-navigation retry and `settle`'s loop. Caught in
  `Run.settle` (the action was sent and its page closed the tab, or the user did while it settled, here or in a
  tab it adopted): `closed tab: <url>`, switch to `opener`, then the act ends as usual (`url=` of the opener, and
  the challenge check there). The HTTP status check runs only when the act ends in its own tab or one it opened: an
  opener that existed before the act holds a page the act did not load (R2-1). Caught in `act` from the action before
  its settle (V146-1: `type` mid-text, a pointer move the user cut short): the same switch, then exit 1 `error: the tab
  closed before <command> finished: …`, since abx cannot tell how much reached the page. No open opener → `error: this tab closed and no tab that
  opened it is open; …`, and the next command opens a new window. Anywhere else (a read command such as `wait`, or
  an act's reads before its action or after its settle) → exit 1 `error: this tab closed; the next command continues
  in the tab that opened it …` (V146-2), and the next command does.
- New tabs: `Target.getTargets` before each act and again after settle (retry up to 2 s; the tab may start at about:blank
  before Baylands' 302). Adopt a new `type:"page"` target only if its `openerId` == current target (set even for rel=noopener
  [TESTED, evidence/04-review-r2/opener-check.txt]); never adopt orphans (another agent's window or a user tab). Adopt = attach, send focus
  emulation, settle there, then report `new tab: <url>`; the agent's current target becomes it. `<url>` is the URL
  Chrome lists the tab at, or `?` when it lists "" (a tab a page script opened, #336). Until the tab's first page
  arrives, Chrome shows an empty document there that reads as about:blank, and it answers reads at once instead of
  holding them (#235 holds them only in a tab whose page has committed). That document's history entry has no URL, so
  `Tab.location` gives "" (the act prints `url=?`), and `snapshot` and `text` exit 1 `the page is still loading, or
  the link that opened this tab led to no page` (#336): a link answered with 204 No Content leaves the tab the same way.
  Between commands: `close()` saves as `seen` the page targets open when the command attached plus its current tab;
  the next command's `attach()` adopts a page not in `seen` whose `openerId` is the current target (a late
  `window.open`, #4/#33, or one opened while a non-act command such as `wait` ran, #34).
- **Focus restore on every act** (test-writer finding F1: a trusted click on a `target=_blank` link makes Chrome activate
  itself [TESTED, evidence/02-tests-r1/probe-validate.txt]): record the frontmost app (`lsappinfo front`) before the act;
  if Chrome is frontmost after it and wasn't before, re-activate the recorded app before returning (same helper as launch).
- Our Chrome's pid (`chrome_pid`, used by the focus restore and `user_data_dir`) is `lsof -b -nP -t -iTCP:<port>
  -sTCP:LISTEN` with a 2 s timeout. `-b` skips the stat calls that hang while a network mount does not answer; past
  2 s the pid is unknown, so that call neither restores focus nor warns about the profile (#173).
- One CDP connection per command; close at exit. Commands for one agent are serialised with a lock file.

## Commands (cli.py) — output: plain text; line 1 = `ok` or `error: <reason>`; then details
Observe (never paced):
- `abx snapshot [--all] [--max N]` → header `url · title`, then an indented outline of the main frame's AX tree (iframes:
  see "Iframes (#9)" below): interactive roles (link, button, textbox, searchbox, combobox, checkbox, radio, menuitem,
  menuitemcheckbox, menuitemradio, tab, option, listbox, switch, slider, spinbutton, gridcell, treeitem, and
  DisclosureTriangle = `<summary>`; #178) plus headings and named static text, as `- <role> "<name>" [eN]`. Static
  text inside a kept interactive/heading node is left out when the nearest such node has an AX value (the text only
  draws it: a date part's `01` for 1, an empty one's `mm`; an editor listed as textbox below keeps its text lines when
  its value is cut, #286) or a name that already contains it, or when it has no letter or digit (a `×` by
  `aria-label="Close"`); other text, such as an aria-labelled link's visible text, is listed under it (#178). Links
  always add
  `-> <url>` (AX `url` property). Between name and ref: ` = "<AX value>"` when non-empty (whitespace collapsed, cut at
  100 chars) and ` (<states>)` for the AX properties checked/selected/pressed/expanded/disabled/readonly/required/invalid/
  focused that are set (#105; tristate "mixed" prints as `mixed`; Chrome sends aria-invalid "spelling" and "grammar" as
  `invalid` "true", so they print `invalid` too; #274: a submit Chrome's form check refuses leaves the url and shows
  only in `required` and `invalid`).
  A `grid`, `treegrid` or `table` of the page that sets `aria-rowcount` is listed, also without `--all`, its
  contents one level under it, and its states end in the rows it has drawn (#354): the `aria-rowindex` values in it,
  none from inside a grid in it that sets its own `aria-rowcount`, as runs, out of its count, `rows 1, 64-92 of 500`
  (`of unknown` for -1; `500 rows` when no index is a number).
  Chrome's AX tree reports neither attribute. When the AX tree has a grid, treegrid or table, one script in the abx
  isolated world returns the deepest node that holds every element with `aria-rowcount` (open shadow roots
  included), and one `DOM.describeNode` of it reads each count and the row indexes below it. A count that is no
  whole number from -1 up prints nothing. Grids inside iframes show none. `text` is unchanged.
  An editing host with no control role (AX `editable` and `focusable` both set: a role-less contenteditable, Quill's
  editor, a TinyMCE/CKEditor 4 iframe's `<body>`, a designMode document's body; not the document itself) is listed as
  `textbox`, with its text as the value (#286). Something focusable inside an editor (a tabindex child) has both set
  too; it is part of that editor, not a new one, when the control it is listed under is `editable`.
  Skip ignored nodes; collapse generic/none wrappers. `--all` keeps every named node.
  Modal dialogs on screen (rendered nodes with AX `modal` = aria-modal/showModal whose `DOM.getContentQuads` box
  overlaps the viewport; a zero-area box, as in Headless UI, is judged by its first descendant box with area, and with
  none counts as on screen) are listed first, right after the header, then a
  `--- (dialog open: the rest of the page is behind it) ---` line and the page, so the cap never cuts them off (#3).
  An off-screen modal (a closed drawer that keeps aria-modal) and non-modal `dialog`/`alertdialog` nodes keep their
  place in the page.
  Cap (default 12000 chars) with a truncation note. Saves the identity of the document it read (`DOC_JS`'s
  `performance.timeOrigin`, read before that document's AX tree) in the agent state (stale-ref guard).
- `abx text [--max N]` → `TEXT_JS` from the isolated world (#167): `document.body.innerText`, then the text of
  each open shadow root, nested ones too; then the same for each frame `read_frames` lists (as `snapshot` would),
  each under its `- iframe "<name>" -> <url>` line (none for a frame with no text). Capped as a whole. No frame
  listing, so no AX read, when `FRAMES_SEEN_JS` finds, in the page or its open shadow roots, no rendered element
  holding a frame that may show text (an `<object>` or `<embed>` that shows an image holds no frame, and an SVG frame
  shows no text, #301; TELLS B14).
- `abx text <ref> [--max N]` → `SUBTREE_TEXT_JS` on the ref's node (#116), through `Tab.call` in the isolated world of
  the ref's frame (`DOM.resolveNode`, `Runtime.callFunctionOn`): the node's own text by the rule `TEXT_JS` applies
  inside a shadow root (a hidden element gives none, a text node with a box its text), then the text of each open
  shadow root in it. `TEXT_JS` is the same function called on the document. No frame inside the node is read. The ref
  is checked after the read (`check_ref`), so a load before or during the read gives `stale ref, run snapshot` and
  no text. A node the page removed gives the same error: Chrome resolves its backend id until it collects the node,
  and the reader returns null for a node that is not `isConnected`. Capped by `--max`.
- `abx screenshot [path]` → `Page.captureScreenshot`, PNG (default `$ABX_HOME/shots/<ts>.png`), prints path.
Act (paced per domain; each ends with `url=… title=…` plus `new tab: …` / `challenge: …` when relevant, and
`site notes: <path>` when `skills/browser/sites/<host>.md` exists for the landed host and the agent state's
`site_notes` list does not have that host yet — #109; before the url line, `download: <suggested name> (<state>)`
for each `Page.downloadWillBegin` the act's Page-enabled session got, with the state its `Page.downloadProgress`
ended in, `inProgress` if it has not ended within the CDP timeout, 15 s — #290):
- Refs `eN` are refused with `error: stale ref, run snapshot` if the current target differs from the last snapshot's,
  or the page, or an out-of-process frame on a frame ref's way to its node, now shows another document than the one
  the snapshot read there, or one that cannot be read (agent state stores `snapshot: {targetId, doc, frames}`, each
  frame `{frame, owner, parent, oopif, doc}`). The same URL loaded in another renderer process gets new node numbers,
  so an old ref would name another node (#282: it pressed another row's Cancel button and printed ok); a change of
  URL alone (`history.pushState`/`replaceState`, `#hash`) keeps the document and its refs. An in-process frame is
  not bound itself: its nodes are numbered in its parent's process, which never gives an old number to a new node.
  An act checks these documents before its pacing wait, which can last seconds, and again after it, so a load during
  the wait also makes the ref stale (#309).
- **Iframes (#9).** In each document it reads, abx finds the frame owners in the abx isolated world (#301,
  `OWNERS_JS`): every `<iframe>`, `<frame>`, `<object>` and `<embed>` in the document or an open shadow root, read one
  index at a time, with `DOM.describeNode` on each giving its backend id and `frameId`. The AX node with that backend
  id is the frame's, whatever its role: an ARIA role replaces `Iframe` (`region`, `application`, ...), and `<object>`
  and `<embed>` are `PluginObject` and `EmbeddedObject`. An AX `Iframe` node (`IframePresentational` for
  `role="presentation"` or `"none"`, #278) that page script cannot reach (inside a closed shadow root) gets its
  `frameId` from `DOM.describeNode` on its backend id. The `<embed>` in which Chrome's PDF viewer shows the PDF is
  left out until the owner rules on that attach (#393). If `Target.getTargets` has an `iframe` target with that id
  the frame is out of process: `Target.attachToTarget` it (no auto-attach) and read its AX tree on that session; otherwise
  `Accessibility.getFullAXTree {frameId}` on the parent's session. Breadth first, nested
  frames too; captcha/vendor frames (`VENDORS`, by target or document URL) are never read. Frame K's content is listed
  under `- iframe "<name>" -> <url>` with refs `fKeN` (OOPIF backend ids collide with the main frame's); the snapshot
  stores `frames: [{frame, owner, parent, oopif, doc}]` (only when there are frames) and each act re-attaches. Frame
  content's challenge check (`FRAMES_JS` + title) runs on snapshot. Only the page's own modals are moved first.
  Every command that takes a ref (`click`, `type`, `hover`, `drag`, `select`) sends it only to the Tab of its frame
  (`Run.ref_tab`); the Tab is given the plain backend id. Points: everything in `Tab.click_node` is in the page's
  (top-level) viewport; `Tab.cover` converts to its local root's document coordinates itself, and is re-run after
  the pointer moves, as on the page. An OOPIF's quads are local to it, so add its `<iframe>` content-box
  origin (isolated-world script on the owner); the frame's content box is a clip rect like a scroll container (wheel
  over it); hit test in the frame's local root, then each `<iframe>` up the chain must be what its parent hits there;
  a hidden `<iframe>`, or one that is inert or behind a modal in its parent, hides or blocks its content. Input
  (mouse and keys) always goes to the page's session; Chrome routes it, trusted, into the frame [TESTED: spike
  `evidence/issues/9-iframes/r1-coder/spike-2.txt`]. A click into a frame whose `<iframe>` (or an element around it)
  is scaled, rotated, skewed or zoomed is refused, `not clickable (transformed iframe)`, instead of landing somewhere
  else (r1-verifier V1); `click x,y` from a screenshot still works there.
- **Settle** (after open/click/press/back): poll `[location.href, body.innerText.length, readyState, hash of
  innerText]` every 300 ms. A poll is calm when its first three fields equal the previous poll's (the original rule)
  or the whole poll was already seen during this settle (a carousel only repeats text it has shown — #1). Done after
  2 calm polls in a row with `readyState=="complete"`, max 10 s (then report `settle: timeout`). When only the
  "seen before" rule let it stop, report `settle: cycling text (carousel or loading animation); if content is
  missing, abx wait --text "<expected>"`: it stopped earlier than the original rule would have. During
  navigation, `createIsolatedWorld`/`resolveNode`/`callFunctionOn` fail (context destroyed / no frame): count that
  poll as "not settled" — never exit 1 for it. Once a cross-document navigation has started, Chrome holds every call
  that reaches the page (reads, `Page.enable`, the AX tree, layout, hit tests) until the new page commits, and answers
  browser-side ones (history, input, a screenshot) at once (#235;
  `evidence/issues/235-slow-page-not-hung/r1-coder/repro/spike_held.txt`, `spike_calls.txt`). A call on the page's
  session still unanswered at its timeout is therefore judged where it timed out, in `Tab.send` (below): when the
  page still draws it is `Loading`, which a read treats like a navigation's failed read. So a site slower than the 15 s timeout costs a
  settle one 15 s poll and ends it in `settle: timeout`, never in the exit-3 hand-off. The `abx` world's id is asked for (`createIsolatedWorld`, which
  answers with the world the document already has) before every call, never kept: Chrome numbers contexts per
  renderer process, so an id kept across a navigation to another site named the new page's same-origin iframe's
  main world (#187).
- `abx open <url>` → `Page.navigate {url, transitionType:"typed"}`, settle (max 20 s; every other settle max 10 s).
  The open is paced on the URL's host, so a URL with no scheme or no host is a usage error (exit 2) before Chrome is
  touched, except `about:`, `data:` and `file:` URLs, which reach no site and are paced on the empty domain (#176).
  A URL Chrome saves as a file answers `Page.navigate` with `net::ERR_ABORTED` and `isDownload: true`: no failure,
  the tab keeps its page and the act prints the `download:` line (#290). `ERR_ABORTED` without it (an HTTP 204)
  still fails.
  In a crashed tab ("Aw, Snap!") the act's read of the old page times out (15 s); `open` then navigates anyway and
  readies the tab right after `Page.navigate`, so the new document starts visible and focused (#289; TELLS A12). So
  does a tab Chrome holds while a slow site's page is on its way (`ready_tab` is held too; `Page.navigate` is
  browser-side and drops that navigation), so `open` leaves a site that never answers (#235). `abx back` goes on in
  both tabs the same way and readies the tab right after `Page.navigateToHistoryEntry`, which Chrome answers at once
  there too (#334; `evidence/issues/334-back-while-loading/r1-coder/repro/spike_back.txt`).
  `Tab.send` tells the three apart once, where a call timed out, with one `Page.captureScreenshot` on the page's
  session (1 s), and raises the verdict as the exception's type: Chrome refuses it at once for a dead renderer
  (`Crashed`), never answers it for a page a JS dialog or a busy script holds (a plain `TimeoutError`), and answers it
  while it holds the page's calls for a pending navigation (`Loading`, #235). `act` and Run.main only read the type.
  On an out-of-process iframe's own session Chrome refuses every screenshot, so a call there is never `Loading`. A held page keeps the exit-3 hand-off for `open` too, since Chrome's navigation would close
  a dialog the user has not seen. Any command but `open` and `back` in a crashed tab exits 1
  `error: the tab crashed ("Aw, Snap!") — run abx open <url> to load the page again`.
- `abx click <eN | x,y>` → resolve quads; if outside the visual viewport (`Page.getLayoutMetrics().cssVisualViewport`),
  move the pointer (same Bezier path as clicks, from the saved position) over the target's nearest visible scroll
  container (or the page) and wheel toward it (steps of
  80–120 px, each sent 30–90 ms after the read or input before it, never the moment a read the page's long task held
  answers; re-measure each step, ≤30 steps). The pointer wheels only from a point where the
  browser's hit test (`DOM.getNodeForLocation`) finds a node in the page's own document, outside a focused element
  that does not hold the target (a focused number field steps its value on a wheel; a focused `<main>` holding the
  target does not count), whose scroll container is the one to move: where it rests if so, else near the target's
  column on the middle row, then rows further out, then just inside the container's top and bottom edges in that
  column and its left and right edges, each first with the points whose content the wheel will carry under it; with
  none (a point in a frame is not judged), where it rests if over that container, else a random point of it. A step
  goes to what is under the pointer when it fires, so the box is re-read after each: a step that did not move it
  ends the burst (a map that zooms gets one step, not a burst), and the node it went to is not wheeled from again in
  that act; after such a step the pointer wheels only from a point that passes, else `off-screen` (#287). Guard: size ≥ 4 px, not `visibility:hidden`, opacity > 0.1,
  and the node `DOM.getNodeForLocation` hit-tests at the point is the element or inside it; if the box is clipped by a scroll container (F2), keep wheeling
  until the hit-test passes or 30 steps, — else `error: not clickable (covered by <tag> | hidden | not an element)`
  (D9); a guard script that throws fails the command and nothing is pressed (#108). A point outside the on-screen
  part of a strip that scrolls sideways (the element's nearest ancestor with overflow-x auto|scroll and more to
  scroll, on its containing-block chain, #182) is wheeled across that strip once nothing cuts it off vertically:
  deltaX steps (same shape as the vertical ones), the pointer over the strip on the point's row, toward the middle of
  the strip's on-screen part (inside the viewport and every frame around the element's). The page itself is never
  wheeled sideways, so an element off screen with no such strip stays `off-screen`. A point covered inside the
  viewport (a fixed or sticky header or footer, #174) is wheeled toward the middle of the innermost scroll container
  or frame around the element (else the page), with the pointer first on that area's middle row, and hit-tested
  again; a cover in a frame around the element's is judged there and wheeled with the pointer over it, so that frame
  gets the wheel event. Refused with the cover's reason and no wheel when
  the hit node spans its frame's viewport (a backdrop) or is in a frame neither the element's nor around it, or the
  browser hits the same node at the click point's x on the middle row, where the wheel would bring it; refused the
  same way when a wheel leaves the point under the same cover (the box stopped, or the cover moved with it). On that
  error only (#2), `Tab.name_cover` reads this frame's AX tree and `describe_cover` may name the cover as
  `<role> "<name>"` plus ` (close: <ref>)` (a button/link in it whose whole name is close/dismiss [this/the] [dialog/modal/…],
  ×, no thanks, not now or maybe later — never "Close account"; the ref as `snapshot` prints it, `fKeN` in a frame). Only something that holds the hit point is named — a dialog or
  named non-generic ancestor of the hit node that does not hold the target, or the one shown dialog inside a hit node
  that spans the viewport (a backdrop) — or the one shown dialog the page declared modal (AX `modal`) when the hit
  node is such a backdrop. Shown = box on screen (as `on_screen`) and not transparent/visibility:hidden. Anything
  else, or the hit node holding the target (pointer-events:none), keeps `covered by <tag>`
  (`evidence/issues/2-name-covering-dialog/design.md`, rules R0–R6). Also refused
  before any pointer input: a press on a natively disabled control (`:disabled`, `disabled`: Chrome sends it no
  mousedown or click; `hover` still moves onto it, and `aria-disabled` is not checked, #277), an element in an
  `inert` subtree (`inert`) or outside an open `:modal` element
  (`covered by dialog "<name>"`) — hit-testing does not report a modal's `::backdrop`
  as a cover (#42); with stacked modals only the ones not blocked by a higher modal count.
  The hit-test runs again after the pointer has moved and before the press: the path can leave a hover menu,
  which closes; then the same error, and nothing is pressed (#7). `hover` presses nothing, so after its move
  it only re-checks that the element is still rendered (`hidden` when a menu closed): what the hover reveals
  may cover the element, and that is the hover working.
  Point: random inside inner 60 % of the part of the box its clipping ancestors show (#181, `CLIPS_JS`): each
  ancestor on its containing-block chain (an absolute box skips static ones, a fixed box escapes all) clips the axes
  whose overflow is not `visible`, as does each frame's viewport. A clip is its padding box as rendered: scaled by its
  rendered over its layout size, so scale and zoom on it or around it count; a rotated, skewed or mirrored one (a
  negative scale, `rotateY(180deg)`), or one inside such a box, or an `<svg>`, is its bounding rect, which holds all
  it shows. Every clip cuts the box's width; when that leaves nothing and a strip scrolls sideways around the element
  (`STRIP_JS`), the width stays whole and the strip is wheeled across as above (#182). Only the clips inside the
  innermost vertical scroller or frame viewport cut its height: the wheel moves the element past that one and the
  clips around it (that axis is wheeled as above). Nothing left → `not clickable (scrolled out of its container)`
  before any pointer input. The wheel path keeps `clips` (`SCROLLER_JS`'s container and the frames); the cut comes
  from `Tab.cuts`. On a range `<input>` (`RANGE_JS`) the box is its thumb's, the DIV with id
  `thumb` in its user-agent shadow tree (`DOM.describeNode`, depth -1, pierce; Chrome 158): Chrome moves the thumb to
  a press anywhere else on the range and sets a new value, and a press on the thumb only focuses it (#346). The point
  stays inside the shown part of the input's own box: a custom thumb can overflow its range, and an `overflow:hidden`
  box around the range can crop that part, where Chrome hit-tests what lies behind. With no overlap, the thumb's whole
  box. Every guard and hit test above still judges the input. A hit on the thumb counts as a hit on the input, and a
  cover's error names what covers the input. On any other `<input>` (`INPUT_JS`) the box is its text area's, the DIV
  with id `editing-view-port` in the same tree, when it has one (Chrome 159). Chrome draws a number field's spin
  arrows beside it, at the right end of the box and at the left end in a right-to-left field, and a search field's
  clear button. A press on the arrows steps the value before any key, so `type 150` into an empty field could leave
  1150, and a press on the clear button empties the field (#412). A field without that DIV keeps its own box. When
  that DIV has no width, as in a number field narrower than its arrows, the arrows cover the rest of the text line,
  and a press is refused before any input: `not clickable (no room for text beside its buttons)`. `hover` still moves
  over the field.
  Path: from the last pointer position (agent state `"mouse":[x,y]`;
  unknown → random point near viewport centre, never (0,0)), cubic Bezier with jittered control points, 8–16 ms
  between moves, duration ≈ 250 + 120·log2(1+dist/width) ms ±25 %, ease-in-out. The control points stay inside the
  viewport (the bow flips side, or flattens when neither side has room), so the path never leaves the document; no
  `mouseMoved` at all when the pointer already rests on the point in a document that has seen it there (#183). A
  document that loaded under the resting pointer has not: the agent state keeps `"mouse_doc"`, the
  `performance.timeOrigin` of the document the pointer last moved in, and a click at the resting point on any other
  document arrives from 20–40 px away. `mouseMoved` (buttons 0) … `mousePressed` (button left, buttons 1, clickCount
  1), hold 40–140 ms, `mouseReleased` (buttons 0, clickCount 1). Then settle.
- `abx hover <eN>` (#7) → the `click` path and guards above, ending with the last `mouseMoved` inside the element and
  no press; the pointer position is saved as for a click, and as `"hovered"` for `scroll` (#288). Then settle (a
  hover menu that renders late is in the page before the command returns). Refusals reuse the click wording
  (`not clickable (…)`).
- `abx drag <eN> --to <eM> | --by <dx> <dy>` (#347) → before any input and before the pacing turn, refuse a source
  that is, or sits in, an HTML5 drag source (`HTML5_DRAG_JS`: it or an ancestor in the flat tree has computed
  `-webkit-user-drag: element`, which Chrome's user-agent style gives `draggable=true`) with `drag: this page uses
  HTML5 drag-and-drop, which abx does not drive`. Then the `click` path and guards to the source, as a press (hidden,
  covered, disabled, wheeled into view, the cover checked again after the move). With `--by` the press point comes
  from the part of the source's shown box where a point dx, dy px further is in the viewport too, when there is one.
  Before the press, the drop point: with `--by` the press point plus (dx, dy), and a drop point outside the viewport
  → `drag: the drop point <x>,<y> is outside the viewport (<w>x<h>); nothing was pressed`. With `--to`,
  `Tab.drop_point`, read once the source is in view: a `click_point` (inner 60 %) of the part of the target's box
  inside the viewport and inside every box `Tab.cuts` lists, on both axes (nothing is wheeled to it), then the click's
  hit test (`Tab.hit_cover`) at that point. Where it hits another node, the next point comes from the largest part
  of the remaining part above, below, left or right of that node's box, 4 points at most (#347 R347-1). Nothing on
  screen → `off-screen`; 4 covered points, nothing left beside a cover, or a cover with no node to cut out (one that
  spans the viewport) → the cover's name; either way
  `drag: the drop target <ref> is not clickable (<why>); nothing was pressed` (#347 V347-1). Then
  `mousePressed` (button left, buttons 1, clickCount 1), hold 40–140 ms, `mouseMoved` (button left, buttons 1) along
  `human.mouse_path` from the press point to the drop point (the click's Bezier path and timing, target width 40),
  hold 40–140 ms, `mouseReleased` (button left, buttons 0, clickCount 1) at the drop point, where the pointer stays.
  Before the press, `DRAG_WATCH_JS` adds a `pointercancel` listener in the abx world of the source's document (once
  per document) and clears its flag; after the release `DRAG_TAKEN_JS` reads it. A pointercancel means Chrome started
  its own drag of a link, an image or selected text under the pointer, and the page got no pointerup → exit 1
  `drag: Chrome took the drag over as its own …`. Then settle as `click` does. One pacing turn, `--dialog` as for
  `click`.
- `abx type <eN> "<text>" [--clear] [--settle]` → refuse a native control that takes no text before any input (`NO_TEXT_JS`: an
  input/textarea/select/button/link not matching `:read-write`, except an enabled `<button role=combobox>` (a custom
  select's trigger) → `cannot type into <ref> (<why>)`, #164); click the
  field, or for a date or time `<input>` (`DATE_FIELD_JS`: date, time, month, week, datetime-local) its first shown
  part, the first `role=spinbutton` element in its user-agent shadow tree (`DOM.describeNode`, depth -1, pierce) that
  `STYLE_JS` does not call hidden (a page may hide Month), else the field: keys go to the part a click lands on, and a
  point elsewhere in the box is a later part or the picker (#283). When `STYLE_JS` calls every part hidden and the
  field shown, refuse before any input (`cannot type into <ref> (date or time field shows no part)`): a click on the box
  focuses no part, and the keys change nothing (#312). A hidden field gets the click's `not clickable (hidden)`. With no
  `role=spinbutton` element in the tree, click the field. Then, before any key,
  read focus up to 10 times 50 ms apart (an icon may focus its field late) and refuse if it is still not in an editable
  element: focus in the ref's document on `<body>` (not contenteditable), on such a
  control, or on a non-editable element with a key-activated ARIA role (button, checkbox, link, menuitem*, radio,
  switch, tab) (`FOCUS_JS`, open shadow roots crossed → `nothing typed (focus is on <what>)`); optionally clear (MetaLeft keyDown; keyDown `{key:"a", code:"KeyA",
  windowsVirtualKeyCode:65, modifiers:4, commands:["selectAll"]}` with **no `text`**; keyUp; MetaLeft keyUp; Backspace);
  without `--clear`, when the focused field holds text, the chord `END_KEY_JS` names, so the text is appended wherever
  the click put the caret (#170): `Meta+ArrowRight` (`moveToRightEndOfLine`) in a text, search, url, tel, email,
  password or number input and in any `role=combobox` field (a combobox may take ArrowDown to pick a suggestion), or
  `Meta+ArrowLeft` (`moveToLeftEndOfLine`) when its computed CSS `direction` is `rtl` (Chrome moves to the visual end),
  `Meta+ArrowDown` (`moveToEndOfDocument`) in a textarea or contenteditable, none in a date/time input (an arrow changes
  its value). These keys go out 50–120 ms apart, as `press`'s do (`Tab.keys`). Then per char using a US-layout table (`key`, `code`,
  `windowsVirtualKeyCode`; shifted chars wrapped in ShiftLeft down/up with modifiers 8): keyDown(text) · dwell 50–120 ms ·
  keyUp · flight log-normal (median 140 ms, σ 0.45), occasional 300–900 ms pause. Other printable characters (#10,
  TELLS C15): an accented Latin letter goes on its base letter's key; anything else (CJK, emoji, €, NBSP, and a
  character newer than the running Python's Unicode tables, category Cn, #279) is sent with `code ""` and keyCode 0.
  A control, format, surrogate, private-use or line/paragraph separator character (tab, newline, ZWJ, U+2028) is a
  usage error (exit 2). When the clear or the chord leaves the caret in a `contenteditable=false` part of the focused
  editor, such as a mention chip the click landed on, Chrome inserts no key there, though a page may insert the keys itself:
  the keys go out, and if the editor's text reads the same after the last key, exit 1 `nothing typed (focus is on a
  part of the field that takes no text)` (`CHIP_CARET_JS`, #228; the caret is read from the editor's own root, since
  the document reports a caret inside a shadow root as the host's position). With `--settle`, settle after the last
  key as `press` does (`nav_s` 1.5 s), so the next snapshot
  shows the suggestions a page lists after a debounce and a fetch (#345). Plain `type` does not settle: the settle adds
  about 1.5 s per `type` (DECISIONS.md, #345).
- `abx press <key>` → Enter (`key:"Enter", code:"Enter", text:"\r", windowsVirtualKeyCode:13`), Tab, Escape, Backspace, Delete (`code:"Delete"`, keyCode 46), ArrowUp/Down/Left/Right, PageDown/Up,
  Home, End, Space, or one printable character (#360); optional `Shift+`/`Meta+`/`Alt+`/`Control+` prefixes. Then
  settle. A character goes on the key `human.key_for_char` gives it (the US-layout table `type` uses), with ShiftLeft
  added after the written modifiers when the character needs Shift; with Shift in the chord the key reports its
  shifted character (`Shift+/` is `?`), and after Meta, Control or Alt a letter names its key, lowercase unless Shift
  is in the chord (`Meta+K` is Cmd+K). A repeated modifier (`Meta+Meta+T`), and a modifier on a character
  `key_for_char` puts on no key (code "", such as `Meta+漢`), are `unknown key`. The chord's name, its modifiers in
  Shift, Control, Alt, Meta order then the main key's `code` (`Meta+KeyA`), keys both tables below. Eight chords in `human._RESERVED` (Meta+T, Meta+W, Meta+L,
  Meta+N, Meta+Q, Meta+R, Meta+Shift+T, Meta+comma) are refused as a usage error (exit 2) before anything is sent.
  As Chrome on a Mac sends a chord (#169, TELLS C19): the main key's down carries `commands`, the editing commands
  macOS binds to it (`human._MAC_COMMANDS`: Playwright's `macEditingCommands` rows for Backspace, the arrows, Home,
  End, PageUp, PageDown, `insert*` dropped; `type --clear` takes its `selectAll` from there), without which Blink
  ignores a Cmd chord; the main key carries `text` only with no modifier but Shift, otherwise a `rawKeyDown` with no
  text (no `keypress`). #360 adds no row: Delete and the printable characters send no editing command, except
  `Meta+a`, which sends the `Meta+KeyA` row's `selectAll`.
- `abx scroll <down|up> [px]` → wheel steps. Where `hover` left the pointer (agent state `"hovered"`, the point it
  saved, still equal to `"mouse"`) on a document that has seen it there, from that point with no move, so a list in
  its own pane that was hovered is what scrolls (#288). Only when a wheel there scrolls a pane, a container of the
  page's (`OFF_PANE_JS`, the hit-tested node in this frame), that holds no focused number field: a wheel that scrolls
  the page itself, or that pane, can carry the field under the pointer, and Chrome steps a focused number field instead
  of scrolling (`evidence/issues/288-scroll-keep-pointer/rf1-coder/repro-*.txt`). No other focused element takes the
  wheel, so a result button clicked before the hover does not stop it (`…/rf2-coder/wheel-kinds.txt`, V288-2).
  Otherwise the pointer first moves (Bezier path) to a random point in the central half of the viewport, as before: a
  click or `type` leaves it on what it clicked, such as an item of a scrolling sidebar or a focused number field,
  which a wheel there would scroll or step instead of the page
  (`evidence/issues/288-scroll-keep-pointer/r1-coder/after-act-keep-pointer.txt`).
- Every pointer movement uses the Bezier path from the saved position and saves the final position.
- `abx back` → `Page.getNavigationHistory` + `Page.navigateToHistoryEntry`, then settle once the page has left; the
  entry is taken from a history read after the pacer's wait (R106-1: a page may push entries meanwhile). It is the
  entry before `currentIndex`. While a navigation is pending, Chrome keeps `currentIndex` on the page the tab shows
  when a click or `open` started it, and on the entry a pending back goes to, so `back` goes one entry before that
  (#334; `spike_back.txt` cases L, T and H). Chrome answers when it takes the back, and the page being left stays
  readable, calm and complete until the back commits (a cross-site iframe's slow `beforeunload` delays the start,
  #171). So when the previous entry's URL differs from the URL the page shows and settle stops while the page still
  answers `[performance.timeOrigin, location.href]` as before the back and the history's current entry still has
  the previous entry's URL, wait while both hold (max 10 s from the back). If either changes in time, delete the
  first settle's note (it was about the page left) and settle again; if not, print
  `back: still on its way to <url>; …` and the page left with that note (V6-1, #236).
  The current entry is the page being left again when Chrome drops the back (the previous page answered 204). It
  has the URL left when the back committed in the same document and a single-page app's `popstate` handler put that
  URL back with `history.replaceState` (RV4-1). A back to an entry with the same URL (one the page pushed, or an
  iframe's) prints the same url= either way and never waits, nor does a back from a page abx could not read (still
  loading or crashed, #334). With no previous page (#106): if
  the tab's `openerId` (`Target.getTargets`) is an open page, `Page.close` it on its own session (runs its
  `beforeunload` first, as Cmd+W does; frontmost app restored) and wait up to 2 s for it to leave `Target.getTargets`.
  Gone → make the opener the current target, print `closed tab: <url>` and `url=`/`title=` of the opener. Still open
  (the page asked "Leave site?", or it is slow to close) → exit 3 `error: this tab did not close: it asks before
  leaving ("Leave site?"), or it is slow to close …`, still on that tab, no screenshot (the page cannot answer while
  the dialog is up); if it closes after all, the next command continues in the opener (`attach`, #146). No opener, or it is gone → `error: no previous page in this tab`, nothing closed. Not paced. No
  visibility check on the opener: `visibilityState` follows focus emulation and window occlusion, not which tab
  Chrome shows (`evidence/issues/106-close-tab-opener/r1-coder/spike-visibility-NOTE.md`; TELLS B11).
  If the history read after the pacer's wait has no entry before `currentIndex` (the page went back on its own to
  the oldest entry), `back` loads nothing and exits 1 `error: no previous page in this tab`.
- `abx upload <eN> <file>...` (#8) → `Page.setInterceptFileChooserDialog {enabled:true}` on the ref's session (Page is
  already enabled by the act, #11), guarded click on the ref (`file_ok`: a see-through file input over a non-file ref
  counts as the target; one file input over another does not), wait ≤ 3 s for `Page.fileChooserOpened` (else error),
  refuse a `webkitdirectory` input, 1–3 s pause, `DOM.setFileInputFiles` on its `backendNodeId`; `finally`
  interception off (Page stays enabled so a dialog the upload opens is still answered). Then settle. A ref inside an
  out-of-process iframe is refused (Page is not enabled on that session). Files must exist (else usage error, exit 2).
- `abx wait --text "<substring>" [--timeout s]` → poll `TEXT_JS.includes(<substring>)` every 0.3 s (default 15 s),
  each side's whitespace runs collapsed to one space, the text's with a space added at each end first (#273: as
  `snapshot` prints names; a space at an edge of `<substring>` matches whitespace or the text's start or end).
  Once the page's own text misses, also each frame `read_frames` lists (#167): listed again as soon as
  `FRAMES_SEEN_JS` changes (a late iframe, or one whose cross-site page commits), else after
  max(1 s, 9 × the last listing's time), so a big page's AX reads (TELLS B14) take at most about a tenth of the
  wait. A frame keeps its Tab across listings (one attach, one isolated world). No listing on a page with no frame.
  While the page's own read gets nothing (between documents, or held for a slow site's page: each such read takes
  the 15 s call timeout, #235) frames are not read, and a timeout then takes no error screenshot (its location and
  layout reads would be held too), so the wait ends within one held read of its `--timeout`.
  `wait --gone "<substring>"` (#348) polls the same reads and frame listings until neither the page's text nor any
  listed frame's has the substring; a page that cannot be read does not end it. Timeout: exit 1,
  `timeout: "<substring>" still on the page after <n> s`. Exactly one of `--text`, `--gone` and `--state` (argparse,
  exit 2); `--state` takes `--ref`, and `--ref` takes `--state` (checked in `main` after parsing, exit 2); the parsed
  args hold only the options given, so a wait's action-log row names only those. `--gone` makes only the calls
  `--text` already makes: no new CDP method.
  `wait --ref <ref> --state <state>` (#349) polls the ref's AX node until it is in the state. A state is one AX
  property and the values that count (`page.WAIT_STATES`): `disabled`, `expanded` and `checked` as `snapshot` prints
  them; `enabled` is `disabled` absent or false; `collapsed` and `unchecked` need `expanded` false or `checked`
  "false", so a node with no such property (a plain button) is neither, and a mixed checkbox is neither checked nor
  unchecked. `Tab.ax_node` reads the ref's frame's AX tree and takes the
  node with the ref's backend id; a node that is missing or ignored (display:none, aria-hidden) is hidden, in no
  state, when `isConnected` still holds for it in the abx world, and a stale ref when it does not. The ref is checked
  as an act checks it (`check_ref`) before the wait and on each poll after the read, so a document loaded during the
  wait refuses the ref (`stale ref, run snapshot`) and no node of another document is read as the ref's. A frame
  that has gone (Chrome answers `getFullAXTree` with no frame for an in-process frame's id, or no session for an
  out-of-process one) is a stale ref too. The AX tree is read at the start, then again only once 9 × the last
  read's time has passed. A read that would be the last before the timeout comes at the timeout instead, so the wait
  sees a change that comes just before the timeout, and the timeout names the state the node is in then. Past the
  first read, the reads (TELLS B14) take at most about a tenth of a wait that lasts ten reads or more; a shorter
  wait reads the tree at its start and at its timeout. A 12 s wait on a 16 000-element page stalled it for 1.6 to
  2.1 s: two reads of 0.76 to 0.93 s, at its start and at its timeout, and in 2 of 3 trials a third gap of 0.26 to
  0.36 s between them. Timeout: exit 1,
  `timeout: <ref> not <state> after <n> s; now: <role> "<name>" = "<value>" (<states>)`, `now: hidden` for a hidden
  node. Calls: `Accessibility.getFullAXTree` (as `snapshot`), isolated-world reads (`check_ref`), and
  `DOM.resolveNode` with `Runtime.callFunctionOn` only for a node missing from the tree: no new CDP method.
- Input commands send `Emulation.setFocusEmulationEnabled {enabled:true}` on their session first (B5 [TESTED] with
  patchright doing the same), then `Page.enable` so a JS dialog the act opens is reported to this session (#11): abx
  answers it after `human.dialog_ms` (0.7–4.3 s) per `--dialog accept|dismiss` (default dismiss; prompt accept =
  its default text) and prints `dialog: <type> "<message>" -> accepted|dismissed`. A dismissed `beforeunload`
  (Chrome's "Leave site?": the page stays, with what it holds) ends the act there, never `ok` (#284): exit 3
  `error: this page asks before leaving ("Leave site?") and abx stayed on it — ask the user …`, with no
  `--dialog accept` hint; leaving is the user's call, as on the close path of `abx back`. Focus/blur at command boundaries: measured and reported by the integration test, does not gate (B6, RESEARCH).
- `abx select <ref> "<option>"` (#6) → read the options in the isolated world (refuse non-`<select>`, list boxes,
  disabled), match the label (exact, else ignoring case), click the select (focus; on macOS it also opens the native
  menu, which CDP keys cannot drive), type the label's leading US-keyboard text key by key until `selectedIndex` is the
  option (type-ahead; pauses capped at 600 ms, under Chrome's 1 s type-ahead reset), then click again if the AX tree
  says `expanded`. Never sets the value from script. Then settle.

## Pacing (pace.py) — `$ABX_HOME/pacing.json`, `fcntl` lock
- Per registrable-ish domain (host minus leading `www.`): `open` paces on the URL argument's domain, `back` on
  the domain of the history entry it loads (#275), other acts on the current URL's domain; if an act lands on a different
  domain, set `next_allowed` for that domain too.
  Before an act command: sleep until `next_allowed[domain]`, and reserve the next turn there (`slot + gap`) under
  the lock, so agents on one domain take turns.
  After: `next_allowed = now + gap`, gap log-normal: `open` median 5 s, other acts median 2.5 s, σ 0.4, floored at
  `FLOOR_S` = 1 s, × multiplier. So no two acts on one domain start less than 1 s apart, whatever the agent's think time.
  It replaces only the turn this command's `before` reserved; a later slot found there (another agent's turn, a
  429/503 hold, on the paced or the landed domain) is never shortened (#108, #114).
- Per-window caps (D1, #12): every reserved act slot is recorded per domain (`hist`; an act that lands on another
  domain records it there too). `before` also moves the slot until, for each window, fewer than `cap` recorded slots
  are newer than `slot − window` (later reserved slots count too, erring toward waiting). Defaults
  `{"10s": 5, "1m": 20, "10m": 120, "1h": 400, "24h": 2000}`; `pacing.json` `"caps"` overrides them, `"*"` for all
  domains, a domain's own entry over that, `null` turns a window off; a bad window key is an error. History is pruned
  to the domain's longest window. Waits are printed as `paced: waiting Ns` on stderr before the sleep, with
  ` (cap N per W on <domain>)` when a cap set it, else ` (backoff after HTTP 429/503 on <domain>)` during a 429/503
  streak; the action log row carries `cap` (`"N/W"` or null).
- Longest wait (#189): `before` sleeps at most `ABX_MAX_WAIT` (default 540 s, under the agent's 600 s tool timeout).
  A longer wait raises `pace.TooLong` under the lock before anything is written, and the command ends with
  `error: paced: next act on <domain> allowed in Ns (<cap N per W | backoff after HTTP 429/503>); not waiting`, exit 1,
  no screenshot. A killed wait would have kept its slot (and its `hist` entry) for an act that never ran, pushing each
  retry under a cap a full window later.
- HTTP 429/503 (D12, #13): after an act, if it loaded a new document (`performance.timeOrigin` changed), read its
  `responseStatus` from the navigation timing entry in the isolated world. 429/503 → `Pacer.response` holds the landed
  domain and the act's own domain, each 120 s × 2^(n−1) (n-th in a row on that domain; cap 30 min; +0–20 % jitter),
  never shortening a later slot, and the act prints `backoff: …` with the longer wait. Any other status resets n
  for the landed domain (≥ 400 prints `HTTP <status>`). It resets the act's own domain too, unless an act other than
  `open` started on a 429/503 page or on a page with no status, such as a click on that domain's own 429 page, which
  asked it nothing (#175); the act reads the start page's status with the same timing read before it runs. An `open`
  always resets the opened domain, which answered with the page or a redirect. Retry-After is not readable without
  the Network domain. The status is logged as `status` in the action log. It is read before the act's challenge
  check, so a block page's status counts like any other page's (#276): 429/503 holds the domain, anything else resets
  n as above, and the log row has it. An error status with an empty body is Chrome's own error page
  (`chrome-error://chromewebdata/`; `Page.navigate` reports `net::ERR_HTTP_RESPONSE_CODE_FAILURE`, which `open`
  treats as loaded): its timing entry still carries the status, and `Tab.location` reports the URL it failed to load
  (current entry of `Page.getNavigationHistory`), so the hold lands on the real domain.
  No response at all (refused, DNS, bad port) is the same error page with status 0: the act prints
  `load failed: <net error code>` (its `.error-code` text) and the backoff streak is left alone.
  A page at a URL with no host (about:blank, which a click on a 429 page's own Back button can land on, or a file://
  page, which reads status 200) was sent by no site, so it holds nothing and ends no streak (#175).
  Only a document the site sent for this act is an answer (#285). Two kinds are not, and both are common after
  `back`. One came from Chrome's HTTP cache: its navigation entry's `transferSize` is 0. The other is a back/forward
  cache restore: the same document as before, still holding its first load's entry, whose `performance.timeOrigin` is
  older than the document the act left and whose own clock (`performance.now()`) says it began before the command
  did. The order alone is not trusted: each renderer process fixes the wall-clock offset in `timeOrigin` once, so two
  processes disagree by the wall clock's drift between their starts (NTP slew, a machine sleep), and a fresh 429 could
  read older. For either, the status is logged, an error status prints as
  `HTTP <status> (from Chrome's cache; nothing was sent)`, and `Pacer.response` is not called: no hold, and the
  streak is neither doubled nor ended. When `open` or `back` goes on in a tab it cannot read (still loading or
  crashed, #334), no earlier document is left to order a restore against, so the page's own clock alone decides.
  Chrome's own error page reads `transferSize` 0 even when fetched, so it always
  counts as sent. A value that cannot be read counts as sent too, so a hold is only ever lifted on Chrome's word.
- Challenge seen → multiplier ×2 (max 4), persisted; decays back to 1 after 24 h without one. One multiplier for every
  domain (kept on purpose: DECISIONS.md, #166). A challenge counts once per showing (#166): the agent state keeps
  the challenged document's `performance.timeOrigin` as `challenge_doc`, so the snapshot the skill prescribes after
  the hand-off, or any other look at the same page while the check still shows, does not count it again; a new
  document (a reload, the next page) does, and so does one whose identity cannot be read. A look that reads the
  challenged document and finds no challenge forgets `challenge_doc`, so a check that clears and comes back in the same
  document (a single-page app) counts again. A look that does not read that document leaves `challenge_doc` alone: an
  act's look, which does not see into frames, or a look at another tab. A challenge where pacing is off
  (localhost/127.0.0.1, `ABX_PACE=0`; judged on the page's URL) never counts.
- Prints nothing to stdout; total wait included in the action log.

## Challenge / block detection (after every act, and on snapshot)
Isolated-world check: iframes with src matching `challenges.cloudflare.com|google.com/recaptcha|recaptcha.net|hcaptcha.com|
captcha-delivery.com|px-cdn|perimeterx` **and visible (≥ 30×30 px)** — Cloudflare's invisible `jsd` 1×1 iframe on EZLinks must
not trigger it — or a whole title, in any letter case, that is a vendor's block page: `Just a moment...`,
`Attention Required! | Cloudflare`, `Access denied` alone or as `Access denied | <site> used Cloudflare to restrict
access` (Cloudflare), `Access Denied` (Akamai), `Access to this page has been denied.` (PerimeterX, final `.`
optional), `Pardon Our Interruption`. A title that only contains one of these (a Stack Overflow question about
`Access denied for user …`, a help page titled `Access Denied | Example Docs`) is an ordinary page (#280).
→ print `challenge: <kind> — ask the user to solve it in the "<agent>" window, then continue`,
exit 3 on every look, bump the multiplier (once per showing, see Pacing), screenshot to the run dir.

## Exit codes and logging
0 ok · 1 action/runtime error · 2 usage · 3 challenge/handoff. A call the page left unanswered for its timeout (15 s;
`open`'s `Page.navigate` 30 s) is exit 3 `page not responding (JS dialog open, or page hung)` only when `Tab.send`
judged it held (a plain `TimeoutError`); `Loading` is exit 1 `error: the page is still loading (the site has not
answered yet) — run abx snapshot in a moment` (#235), `Crashed` exit 1 as above (#289). Every command appends one JSON line to
`$ABX_HOME/runs/<YYYY-MM-DD>/actions.jsonl`: ts, agent, command, args (typed text redacted to length), domain, waited_s,
duration_s, result line, url, status (HTTP status of a document the act loaded, else null). Screenshot on error/challenge.

## Skill (skills/browser/SKILL.md)
Frontmatter `name: browser`, description: drive the user's real agent Chrome for any web task. Body: setup (abx on PATH via
`uv tool install --editable ./abx` or `uv run --project abx abx`), the observe→act→verify loop, command reference, rules
(autonomy: ask before book/buy/send/post/delete/account changes; never curl/WebFetch/`fetch()` the target site; don't guess
URLs; don't repeat identical queries; never touch hidden elements; exit 3 → stop and ask the user; stuck → retry once then ≤3
different strategies then report), parallel use (`ABX_AGENT=<name>`, one agent per domain), site notes in `sites/<domain>.md`.
SKILL.md keeps what an agent needs on every task, in at most 2,200 words (`abx/tests/test_skill_size.py`). Six files
under `skills/browser/references/` hold the rest (dates, forms, pages, output lines and errors, each command in full,
pacing), and SKILL.md names each by the case that calls for it (#462). `stealth-check/t_skill.py` runs eight local
tasks with fresh agents to compare two versions of the skill.

## Tests
- Unit (`uv run pytest`): human.py shape/timing properties (path starts at origin, ends at target, monotone-ish progress,
  intervals 8–16 ms, not a straight line for long moves; key timing sd > 5 ms; key table has code/keyCode); pace.py math
  with a fake clock; snapshot formatting from a fixture AX tree; CDP allowlist over `abx/`; createTarget helper called with a
  fake `send` sends `newWindow:true, focus:false`; cdp.py handles a > 1 MiB message.
- Integration `stealth-check/t_abx.py`: throwaway profile + port 9335, runs real `abx` commands against the probe page and
  asserts from the probe log: webdriver false, no cdpNow/cdpEver, no untrusted input, ≥10 mousemoves before each click,
  keydowns == chars typed, click on a hidden honeypot link refused by abx, no focus steal (lsappinfo) during commands.
  Also: key events carry `code`/`keyCode`, Shift around capitals, mousedown `buttons==1`; `--clear` empties the field;
  a `target=_blank rel=noopener` link → new-tab switch; stale ref refused after navigation; delayed-render section →
  settle + `wait --text`; target inside a scrollable div; focus/blur events per command recorded.
  Probe page gains: hidden honeypot link + off-screen input; counters for moves-before-click, scroll-without-wheel,
  key code/keyCode/shift, mousedown buttons, focus/blur; a new-tab link; delayed render; scrollable div.
- Acceptance: on the real `~/.agent-chrome` (port 9222), an agent following SKILL.md completes the Baylands task;
  record result + any site notes in `sites/baylandsgolflinks.com.md`.

## Non-goals now
1Password `--secret`, `batch`, switching tabs (raising an earlier tab without closing the later ones needs
`Target.activateTarget` or `Page.bringToFront`, both on the never list, #350), `js`, console/network
reading, reading `Retry-After` itself (D12, needs network reading; a conservative backoff stands in), dwell scaled by page length (D2).
The skill (`references/pages.md`) notes: if the user moves the real mouse over an agent window the pointer appears to
jump (harmless).
