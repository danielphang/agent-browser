# #301: frames whose owner element has an ARIA role, and `<object>`/`<embed>` pages, are listed by no command

**Goal.** abx sees inside every frame a page shows, whatever AX role Chrome gives the element that holds it. An
`<iframe role="region">`, an `<iframe role="application">`, an `<object data=page.html>` and an `<embed src=page.html>`
get the same treatment as a plain `<iframe>`: `snapshot` lists the frame's content with `f<k>e<id>` refs under an
`- iframe` line, `text` prints its text, `wait --text` finds that text, and `click` on one of its refs reaches the frame.
Today `read_frames` (abx/abx/cli.py) keeps only AX nodes whose role is `Iframe` or `IframePresentational`, and an ARIA
role replaces that role (#278 evidence: r1-coder/ax-roles.txt, ax-raw.txt).

**Out of scope.** Replacing the page AX read in `text`/`wait` with the DOM walk (#218). How frames are attached, read
or clicked once found. Frames inside a closed shadow root that also carry an ARIA role: page script cannot reach them
and their AX role does not mark them (main misses them too). The `- iframe` label stays `iframe` for `<object>` and
`<embed>`.

**Done when / proof.**
- Unit: new tests in abx/tests/test_frames.py (red on main, green on the branch): a page whose frame owners have the AX
  roles `region`, `application`, `PluginObject` and `EmbeddedObject` has each frame listed in `snapshot` with frame
  refs, printed by `text`, found by `wait --text`, and clicked; an `Iframe` the DOM walk cannot see (closed shadow root)
  is still listed. Full unit suite green.
- Integration: stealth-check/www/roleframes.html (region, cross-site application, cross-site role=none, `<object>`,
  `<embed>`); new t_abx.py checks for `wait --text`, `snapshot`, `text` and `click` on each, and every check that passes
  on main still passes.
- Reproduction on main: r1-coder/repro-main.txt (snapshot and text show only the role=none frame; `wait --text`
  times out for the region and the object frame).

**Tier.** small: frame discovery in `read_frames` plus one page script in page.py. It uses only allowlisted CDP methods
(`Runtime.evaluate`, `Runtime.callFunctionOn`, `DOM.describeNode`) and is easy to undo.
