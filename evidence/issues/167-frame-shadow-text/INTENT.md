# #167 `text` and `wait --text` cannot see iframe or shadow-root content that `snapshot` lists

**Goal.** `abx text` and `abx wait --text` read `document.body.innerText` of the top document only. Text in an
iframe (a booking widget, same-site or cross-site) or in an open shadow root (a web component) is missing, so
`wait --text` times out on content `snapshot` already lists and `text` prints the page shell. When this is done, both
commands see the same frames `snapshot` lists and the text of open shadow roots:
- one page-text reader in `page.py`: the document's `innerText`, then the text of each open shadow root (nested ones
  too), run in the abx isolated world of the page and of each frame `Run.read_frames` lists (captcha/vendor frames
  stay skipped, never attached);
- `text` prints the page's text, then each frame's text under the `- iframe "<name>" -> <url>` line the snapshot
  uses (frames with no text get no line);
- `wait --text` succeeds when the page or any listed frame contains the text. It lists frames only after the page's
  own text misses, and again about once a second, so a widget that loads late is found.

**Smallest change.** No new CDP method (`Accessibility.getFullAXTree`, `DOM.describeNode`, `Target.attachToTarget`,
`Runtime.evaluate` are already on the allowlist and already used by `snapshot` for frames, TELLS B13). `read_frames`
also returns each frame's `- iframe` line, built by the same helper `format_snapshot` uses. Settle is left alone
(#136 is open on it).

Real-Chrome 158 spikes back the reader (`r1-coder/spike/spike-shadow.txt`): `body.innerText` omits every open
shadow root; the reader keeps their rendered text (style text, `display:none` hosts and `visibility:hidden` text
out; `display:contents` wrappers kept; slotted light text only once), at ~3 ms a call on a 20 000-element page.
`Accessibility.getFullAXTree` did not fail once in 76 reads across a 2 s pending navigation and its commit
(`r1-coder/spike/spike-nav-ax.txt`), so the frame listing in `wait` rides out navigations like its text read.

**Out of scope.** Closed shadow roots (unreachable from page script, isolated world included). Placing frame or
shadow text at its position in the page (it follows the page's text). `settle` (#136). `text <eN>` (#116). A new tab
opened during `wait` (#130).

**Done when / proof.**
- Unit (`abx/tests/test_frames.py`, its FakeChrome): `text` prints each frame's text under its `- iframe` line,
  in order, a frame with no text gets no line, `--max` caps the whole output, a captcha frame is never attached or
  read; `wait --text` exits ok on text only in the same-origin frame and only in the cross-site frame, finds a frame
  that appears after the first listing, does not list frames when the page itself has the text, lists them about
  once a second, and still times out (`error: timeout …`) when no frame has it. Red on main's code, green on the
  branch.
- Integration (`stealth-check/t_abx.py`, local pages only, throwaway Chrome on 9335): on `frames.html`,
  `wait --text` exits 0 on each frame's click result; on `frames.html?late=…` (a cross-site iframe the page adds
  late, plus late text in the same-origin frame) `wait --text` exits 0 within the render delay and `abx text` prints
  both under their `- iframe` lines; on a new `shadow.html` (a component that renders into an open shadow root after
  800 ms, with a nested component and a `<style>`), `wait --text` exits 0 on both texts and `abx text` prints them
  without the CSS. The same t_abx.py at the tests commit (main's code) fails exactly these new checks.
- Docs: `skills/browser/SKILL.md` (`text`, `wait`), `DESIGN-abx.md`, `TELLS.md` B13 (text/wait attach to the
  frames snapshot lists), `DECISIONS.md`.

**Tier.** small: two observe commands in `cli.py` and one reader in `page.py`; read-only, no input, no new CDP
method, no persisted state change; easy to undo. Screen locked at start (`r1-coder/screen-state.txt`): focus checks
run as not-exercised.
