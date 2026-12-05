# #109 — open/click: point at the site notes file when one exists for the landed host

**Goal.** After an act (open, click, type, press, scroll, back) prints its `url=` line, abx prints
`site notes: <path>` when `skills/browser/sites/<host>.md` exists for the host it landed on (host = `pace.domain_of`,
no leading `www.`), once per agent and host (remembered in the agent state file `~/.abx/agents/<agent>.json`).
This turns SKILL.md's "read the notes before working on a site" from something the agent must remember into
something the tool output says at the moment it matters.

**Out of scope.** No browser behaviour change and no new CDP method; snapshot/text/wait/screenshot do not print it;
writing notes stays the agent's job (SKILL.md); ACCEPTANCE.md wording (#17).

**Done when / proof.** `abx/tests/test_site_notes.py` (temp sites dir, fake CDP driving `Run.act`): line follows the
url line, `www.` stripped, said once per agent+host and remembered across commands via the state file, nothing for a
host without notes or an unreadable url, and the default folder is the shipped `skills/browser/sites`. Full unit suite
green. Integration not run (lane A owns the ports; the change adds an output line only, no browser behaviour).

**Tier.** small (one module, an extra stdout line, easy to undo).
