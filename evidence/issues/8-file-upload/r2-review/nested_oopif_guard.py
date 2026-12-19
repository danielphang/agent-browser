"""R2-1 data-model check: a frame Tab built the way Run.frame_tab builds it for an in-process iframe nested inside an
out-of-process (cross-site) iframe. cmd_upload guards with `el.oopif`; the session it then uses is the OOPIF's."""
from abx.page import Tab

top = Tab(None, "TOP", "S-top")
oopif = Tab(None, "F1", "S-oopif", parent=top, owner=11, oopif=True, key=1)
nested = Tab(None, "F2", oopif.sid, parent=oopif, owner=22, oopif=False, key=2)  # frame_tab: sid = parent.sid
print("nested.oopif =", nested.oopif, "-> cmd_upload's guard `if el.oopif` does not refuse")
print("nested.sid =", nested.sid, "top.sid =", top.sid, "-> intercept/event go to the OOPIF session (no Page.enable there)")
print("nested.root() is oopif:", nested.root() is oopif, "-> `el.root().oopif` (or el.sid != self.tab.sid) would refuse")
