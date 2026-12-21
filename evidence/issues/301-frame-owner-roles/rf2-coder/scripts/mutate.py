"""Apply one named mutation to FRAMES_SEEN_JS in a copy of abx/abx/page.py (rf2 coder, #301).
argv: path to page.py, mutation id. A to F are the rf1 coder's (rf1-coder/scripts/mutate.py), G the r2 verifier's."""
import sys

HOLDERS = "window.length > [...document.querySelectorAll('iframe, frame, object')].filter(o => o.contentWindow).length"
MUT = {
    "A": (HOLDERS, "window.length > 0", "an <embed> counts while the document has any child frame"),
    "B": ("(f.localName !== 'embed'", "(true", "an <embed> never counts (its contentWindow is undefined)"),
    "C": (".filter(f => f.checkVisibility({visibilityProperty: true})\n    && !f.type?.startsWith('image/') && !f.getSVGDocument?.()\n"
          "    && (f.localName !== 'embed'\n      ? f.contentWindow\n      : " + HOLDERS + "))",
          ".filter(f => f.checkVisibility({visibilityProperty: true}))", "the fix reverted: every rendered owner counts"),
    "D": ("!f.type?.startsWith('image/') && !f.getSVGDocument?.()", "true", "an SVG counts like any frame"),
    "E": ("!f.type?.startsWith('image/')", "true", "an element's image `type` is ignored"),
    "F": ("!f.getSVGDocument?.()", "true", "an SVG document page script can read is ignored"),
    "G": ("? f.contentWindow", "? true", "an <object> counts whatever its contentWindow (the V1 fix's own clause)"),
}
path, mid = sys.argv[1], sys.argv[2]
old, new, why = MUT[mid]
s = open(path).read()
assert s.count(old) == 1, old
open(path, "w").write(s.replace(old, new))
print(f"## mutation {mid}: {why}")
