"""Build the reviewer's prototype of the r2-review B3 suggestion from HEAD's page.py (argv[1], edited in place):
main's pixel decides every cover as on main; the other whole pixels around the point only add the card's OWN control
(rf2 F1), so no edge, no client-area clip and no CDPError past the viewport."""
import sys
p = sys.argv[1]
s = open(p).read()
def sub(old, new):
    global s
    assert s.count(old) == 1, old[:80]
    s = s.replace(old, new)
sub("""      const r = c.getBoundingClientRect(), x = r.x + c.clientLeft, y = r.y + c.clientTop;
      return [x, y, Math.min(c.clientWidth, r.right - x), Math.min(c.clientHeight, r.bottom - y)];""",
    """      const r = c.getBoundingClientRect();
      return [r.x, r.y, r.width, r.height];""")
sub("""                edge = min([vw] + [r[0] + r[2] for r in clips]), min([vh] + [r[1] + r[3] for r in clips])
""", "")
sub("reason = await self.cover(backend_id, px, py, file_ok, edge)", "reason = await self.cover(backend_id, px, py, file_ok)")
sub("await self.cover(backend_id, px, py, file_ok, edge) if press", "await self.cover(backend_id, px, py, file_ok) if press")
start = s.index("    async def cover(self, backend_id, x, y, file_ok=False, edge=(math.inf, math.inf)):")
end = s.index("    async def name_cover(self, hit, target):")
s = s[:start] + '''    async def cover(self, backend_id, x, y, file_ok=False):
        """'' if the node the browser hit-tests at page viewport point (x, y) is the element or inside it, and (in a
        frame) each <iframe> around it is what its parent hit-tests there; else why not. The other whole pixels around
        the point only look for a control of the element's own (OWN), which a press there can meet (#165 rf2)."""
        root = self.root()
        (ox, oy), (sx, sy) = await root.origin(), await root.scroll()
        lx, ly = x - ox + sx, y - oy + sy
        for hx, hy in product(sorted({math.floor(lx), math.ceil(lx)}), sorted({math.floor(ly), math.ceil(ly)})):
            first = (hx, hy) == (math.floor(lx), math.floor(ly))
            try:
                r = await self.send("DOM.getNodeForLocation", {"x": hx, "y": hy, "includeUserAgentShadowDOM": True,
                                                               "ignorePointerEventsNone": False})
            except CDPError:
                if first:
                    raise
                continue
            if r.get("frameId", self.target_id) != self.target_id:
                if first:
                    return "covered by iframe" if self.parent is None else "covered (by something outside its frame)"
                continue
            hit = r["backendNodeId"]
            if hit != backend_id and (reason := await self.call(
                    backend_id, COVER_JS, {"objectId": await self._object(hit)}, {"value": file_ok})):
                if reason.startswith(OWN):
                    return reason
                if first:
                    return await self.name_cover(hit, backend_id) or reason
        return await root.parent.cover(root.owner, x, y) if root.parent else ""

''' + s[end:]
open(p, "w").write(s)
