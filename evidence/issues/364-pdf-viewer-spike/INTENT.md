# #364 Spike: can abx read the text of a PDF in Chrome's viewer with allowlisted CDP calls only?

**Goal.** Find out, by measurement on local pages and a throwaway Chrome, whether abx can read the text of a PDF that
Chrome shows in its built-in viewer using only the CDP methods on the allowlist in `abx/tests/test_allowlist.py`, and
say which path reads it, if any. The spike adds a fixture and evidence and changes no abx code.

**Out of scope.** Any change to `abx/abx/`, `abx/tests/` or `stealth-check/t_abx.py`. Attaching to a kind of target
abx does not attach to today (an extension frame or an extension target): if reading the text needs that, the spike
stops there and the owner rules. Real websites. Downloading the PDF and reading it outside Chrome.

**Done when / proof.**
- `stealth-check/make_pdf.py` (standard library only) writes `stealth-check/www/doc.pdf`, a two-page text PDF whose
  page 2 holds a known sentence; `stealth-check/www/pdflink.html` links to it once in the same tab and once with
  `target=_blank`.
- Raw output in `r1-coder/`, with the Chrome version, of: what `abx snapshot`, `abx text` and
  `abx wait --text "<page 2 sentence>"` print after clicking each link; whether `Accessibility.getFullAXTree` on the
  tab's session includes the PDF's text; whether `Target.getTargets` lists the viewer's frame or an extension target,
  and whether reading it would need a new attach or a method off the allowlist.
- `REPORT.md` in the evidence folder opens with the findings note: which path reads the text, if any.
- A follow-up issue is filed: labels `enhancement`, `cuj` with a Done-when on the same fixture if allowlisted calls
  reach the text; with `needs-user` as well if they need a new kind of attach or a method off the allowlist.
- `git diff origin/main -- abx/abx` is empty.

**Tier.** small: fixtures and evidence only, no abx code. No tests-first commit (no abx behaviour changes); the proof is
the measurement run and the diff.
