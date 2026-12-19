# #233 After Chrome shows a page it prerendered in the agent tab, abx reads and acts on that page again

**Goal.** A page can prerender the next page with `<script type="speculationrules">`. When a click then shows that
page, Chrome keeps the tab's target but gives its main frame a new id. abx assumed the main frame's id is the target
id (DESIGN-abx.md "The main frame's frameId == its targetId"). It asked for its isolated world with that id, so Chrome
answered `No frame for given id found` from then on. The click printed `settle: timeout` and `url=?`. Every later
command in the tab printed an empty url and title, empty `text`, `stale ref`, `url=?` after `open`, and action-log rows
with url '' and domain ''. After this change abx uses the main frame id Chrome reports, so those commands read and act
on the shown page, also in the command whose click shows it.

**Out of scope.** Making Chrome prerender while abx is attached (Chrome turns prerendering off for a tab with a
DevTools session, `PrerenderingDisabledByDevTools`; a possible tell, proposed as its own issue). Tab-closed handling
(#146, PR #232). Any change to how abx clicks or reads a page that was never prerendered.

**Done when / proof.**
- Unit (`abx/tests/test_prerender.py`): a fake Chrome whose main frame id differs from the target id, as after an
  activation. `text` prints the page's text, `snapshot` heads with its url and title, and a `click` on a ref presses
  the element. A second fake changes the main frame's id when the click presses (the click that activates the page):
  the click prints `url=<shown page>` and no `settle: timeout`. Red on main.
- Integration (`stealth-check/t_abx.py`, new check, local pages `stealth-check/www/prerender*.html`). The start page
  goes to a results page 4 s after a click, while no abx command runs. The results page prerenders its first link.
  `abx click` on that link prints the detail page's url. The page says it was prerendered and activated. `abx text`
  shows its list, `abx snapshot` heads with its url, and a click on its button lands.
- Main-vs-branch: the same sequence on a throwaway headless Chrome with main's abx code and with the branch's
  (`r1-coder/main-vs-branch.txt`).

**Tier.** high: one new CDP method, `Page.getFrameTree` (read-only, answered by Chrome's DevTools agent, runs no page
script, enables no domain). It is sent only after Chrome refused the main frame's id. The decision goes to DECISIONS.md
and TELLS.md. Design note: `Tab` gets `frame_id` (the target id for the page, the frame id for an iframe). `Tab._world`
reads the main frame's id once more when Chrome answers `No frame for given id found` for the page, and retries. Every
place that compared a hit test's frame id with the page's target id compares it with `frame_id`. The r1 reviewer
reviews this note together with the diff. No separate design-review agent runs: this coder session has no subagent
tool.

**Interpretation.** "`abx text` shows the list" in the issue's Done-when is read as: the activated page's text,
which is a list of results details, is printed.
