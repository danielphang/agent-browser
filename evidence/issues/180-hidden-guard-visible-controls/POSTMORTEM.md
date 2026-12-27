# Postmortem: #180 (PR #255), burn-down loop 6

- **Outcome.** Abandoned for this loop at the loop cap; PR #255 is back to draft and not merged. One blocking finding
  is open: the checkbox see-through exemption in `STYLE_JS` (`under` and `thru`, `abx/abx/page.py`) ignores a filter,
  mask or clip-path on the box around the input. The branch ticks an invisible MUI-shape checkbox in a
  `filter:opacity(0)` or transparent-mask wrapper (MF1, MM1), and wheels 5 times toward one in a
  `clip-path:inset(50%)` wrapper (MC1). Main refuses all three as `hidden` with no event
  (`r5-verifier/main-vs-branch.txt`; finding R5V-1, carried as G6-1 in `r5-gatekeeper/verdict.json`).
- **Earliest stage at fault.** The design note (`design.md`). Its rules relax the D9 hidden test on two paths (the
  checkbox exemption in `STYLE_JS` and the redirect in `TARGET_JS`) and judge "shown" with `checkVisibility` and a
  few named properties. It lists no CSS that hides paint while leaving a box. Three rounds in a row then failed on a
  new property of that kind: a clip or clip-path on the picked node (r2-review2, fixed in c3), a mask or filter on the
  picked node (r4-verifier2, fixed in rf4), and the same three on the checkbox path (r5-verifier). Each fix wave
  closed one path for one property.
- **What its gate let through.** This folder holds no design-review verdict, and the verifier rounds after each fix
  wave checked only the given finding's path. The rf4 fix wave read `mask-image` and `filter` in `shown`
  and left `under` on `checkVisibility({opacityProperty, visibilityProperty})`.
- **Rule that would have stopped it.** A design that relaxes a D9 hidden rule lists every CSS property that can hide
  paint while keeping a box (opacity, visibility, clip, clip-path, mask-image, filter, overflow clipping) and states,
  for each path that relaxes the rule, how that property is treated, with one fixture per property and path.
- **Next step.** Burn-down order (2): tier high. Before code, a negative-case design note reviewed by a fresh agent:
  one "is it painted" test shared by `under` and `shown`, the table above, and the cost of each choice. Inputs:
  - r5-verifier's fix for R5V-1: take `thru` only when no clip, clip-path, mask-image or filter other than none sits
    on the input or an ancestor.
  - A page-wide filter turns the redirect off. With `html{filter:grayscale(1)}` the branch refuses a sr-only toggle
    with a visible label (TF1) and a `display:contents` link with a visible box (P1) as `hidden`, as main does, while
    the MUI-shape checkbox (MU) still works (`r5-verifier/main-vs-branch.txt`, rows 'Gray toggle TF1' and 'Plain box
    link P1' on `r5gray.html`). R5V-1's fix as written extends that cost to MUI checkboxes. The r5 verifier suggests
    counting a filter only when it holds `opacity(...)` at or near 0, counting a mask only when it hides the node's
    box, or ignoring a filter or mask on `<html>` and `<body>`.
  - Main's own gap for links with a box (#490) needs the same test in `STYLE_JS`.
- Evidence: `r5-gatekeeper/gates.txt`, `r5-gatekeeper/spot-check.txt`, `r5-verifier/verdict.json`,
  `r5-verifier/main-vs-branch.txt`, `r5-verifier/r5-branch.png`.
