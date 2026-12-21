"""Apply one named mutation to abx/abx/page.py's FRAMES_SEEN_JS (rf1 coder, #301). argv: mutation id."""
import sys

HOLDERS = "window.length > [...document.querySelectorAll('iframe, frame, object')].filter(o => o.contentWindow).length"
MUT = {
    "A": (HOLDERS, "window.length > 0", "an <embed> counts while the document has any child frame (the r1 verifier's suggestion)"),
    "B": ("(f.localName !== 'embed'", "(true", "an <embed> never counts (its contentWindow is undefined)"),
    "C": (".filter(f => f.checkVisibility({visibilityProperty: true})\n    && !f.type?.startsWith('image/') && !f.getSVGDocument?.()\n"
          "    && (f.localName !== 'embed'\n      ? f.contentWindow\n      : " + HOLDERS + "))",
          ".filter(f => f.checkVisibility({visibilityProperty: true}))", "the fix reverted: every rendered owner counts"),
    "D": ("!f.type?.startsWith('image/') && !f.getSVGDocument?.()", "true", "an SVG counts like any frame"),
    "E": ("!f.type?.startsWith('image/')", "true", "an element's image `type` is ignored"),
    "F": ("!f.getSVGDocument?.()", "true", "an SVG document page script can read is ignored"),
}
old, new, why = MUT[sys.argv[1]]
p = "abx/abx/page.py"
s = open(p).read()
assert s.count(old) == 1, old
open(p, "w").write(s.replace(old, new))
print(why)
