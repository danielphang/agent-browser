# Issue #66 — click on a StaticText ref always fails (covered by <parent>)

**Goal.** `abx click eN` on a `StaticText` ref (label text, paragraph text, a span used as a link) clicks the text
when nothing covers it, instead of always failing with `not clickable (covered by <parent tag>)`. The guard keeps
working for text: covered text is still refused, and invisible (opacity 0) text is refused as `hidden`.

Cause. `DOM.getNodeForLocation` returns an element, never a text node. `COVER_JS` walks up from the hit looking for
`this`; when `this` is a text node the hit is its parent element, so the walk never finds it. Second, latent: when
`this` is a text node, `STYLE_JS` throws (`Text` has no `getBoundingClientRect`, `getComputedStyle` needs an element),
`Tab.call` drops the exception and returns `None`, so the hidden check silently passes. Today the cover bug masks this
(opacity-0 text is refused as "covered by span"); fixing cover alone would let abx click an invisible text honeypot.

**Out of scope.** The snapshot format (StaticText keeps its refs); `abx upload` (not on main; PR #65); `Tab.call`
ignoring `exceptionDetails` in general (proposed as a separate issue); no new CDP methods.

**Done when / proof.** Integration (`stealth-check/t_abx.py`, local probe page only), new checks appended:
1. clicking the StaticText of `<label><input type=checkbox>I agree to terms</label>` exits 0, the probe records a
   trusted mousedown on the label and the checkbox ends up checked;
2. a StaticText under an overlay is refused `not clickable (covered by div)` with no mousedown on it;
3. an opacity-0 StaticText is refused `not clickable (hidden)` with no mousedown on it.
Red run on the tests commit (1 fails on main), green run on the fix; unit suite green; tests diff only additions.

**Tier.** small (one module, `abx/abx/page.py`, two JS snippets; no new CDP method; easy to revert). Input/stealth
guard behaviour is touched, so the integration run is required.
