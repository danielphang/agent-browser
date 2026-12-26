"""#2: a covered-click error names what covers the element, as the snapshot would, and its close control's ref.
`page.describe_cover(nodes, hit, target, *, spans, shown)` -> (label, close backend id or None), or None to keep main's
`covered by <tag>`. Rules R0-R6 and the negative-case matrix: evidence/issues/2-name-covering-dialog/design.md.
One test per matrix row that an AX tree can express (`native` is refused earlier by BLOCKED_JS, #42, and is not here);
the real-Chrome rows are stealth-check/t_abx.py "cover: ..." and the matrix run over design-pages/."""
import asyncio

import pytest

from abx import page
from abx.cdp import CDPError
from abx.page import Tab


def n(nid, role, name="", children=(), parent=None, ignored=False, modal=None, backend=None):
    """An AX node shaped like Accessibility.getFullAXTree's (l3-designer/ax-spike.txt); backend id = nid."""
    node = {"nodeId": str(nid), "ignored": ignored, "role": {"type": "role", "value": role},
            "name": {"type": "computedString", "value": name}, "childIds": [str(c) for c in children],
            "backendDOMNodeId": nid if backend is None else backend, "properties": []}
    if parent is not None:
        node["parentId"] = str(parent)
    if modal is not None:
        node["properties"].append({"name": "modal", "value": {"type": "boolean", "value": modal}})
    return node


def page_of(*body, title="Page"):
    """RootWebArea (1) > body generic (2) > `body` nodes, each (node, *its subtree) with the top node's parent unset."""
    tops = [b[0] for b in body]
    for t in tops:
        t["parentId"] = "2"
    return [n(1, "RootWebArea", title, [2]), n(2, "generic", "", [int(t["nodeId"]) for t in tops], parent=1),
            *[x for b in body for x in b]]


def link(nid=10, parent=None):
    return n(nid, "link", "Target link", parent=parent)


def dialog(nid, name, *, modal=False, close="Close", parent=None, extra=()):
    """A dialog holding `extra` nodes and a button named `close` (nid + 1)."""
    kids = [x for x in extra if x.get("parentId") is None]
    for k in kids:
        k["parentId"] = str(nid)
    return (n(nid, "dialog", name, [int(k["nodeId"]) for k in kids] + [nid + 1], parent=parent, modal=modal),
            *extra, n(nid + 1, "button", close, parent=nid))


def generic(nid, *children, parent=None):
    """An unnamed div holding `children` (each a tuple: node, *subtree)."""
    tops = [c[0] for c in children]
    for t in tops:
        t["parentId"] = str(nid)
    return (n(nid, "generic", "", [int(t["nodeId"]) for t in tops], parent=parent), *[x for c in children for x in c])


def cover(nodes, hit, target=10, spans=False, shown=()):
    return page.describe_cover(nodes, hit, target, spans=spans, shown=set(shown))


# ---- positive rows: the cover holds the hit point, or is the one shown dialog the page declared modal -------------


def test_modal_backdrop_wrapping_dialog_is_named_with_close():
    """modal (issue proof): backdrop wrapping a plain role=dialog (R3)."""
    nodes = page_of((link(),), generic(20, dialog(21, "2027 Links Card", extra=(n(23, "heading", "2027 Links Card"),))))
    assert cover(nodes, 20, spans=True, shown={21}) == ('dialog "2027 Links Card"', 22)


def test_modal_backdrop_wrapping_dialog_needs_spans_and_shown():
    nodes = page_of((link(),), generic(20, dialog(21, "2027 Links Card")))
    assert cover(nodes, 20, spans=False, shown={21}) is None
    assert cover(nodes, 20, spans=True, shown=()) is None


@pytest.mark.parametrize("hit", [21, 22, 23])
def test_hit_inside_a_dialog_names_it(hit):
    """R2: the hit node is the dialog or inside it; no spans or shown needed (it holds the hit point)."""
    nodes = page_of((link(),), dialog(21, "Promo", extra=(n(23, "heading", "Promo"),)))
    assert cover(nodes, hit) == ('dialog "Promo"', 22)


def test_cookie_named_region_over_the_link():
    """cookie (r1): hit on the banner's <p>; the named region around it is the cover, no close control (R4)."""
    nodes = page_of((link(),), (n(30, "region", "Cookie consent", [31, 33, 34]),
                                n(31, "paragraph", "", [32], parent=30), n(32, "StaticText", "We use cookies.", parent=31),
                                n(33, "button", "Accept all", parent=30), n(34, "button", "Reject", parent=30)))
    assert cover(nodes, 31) == ('region "Cookie consent"', None)


def test_ariamodal_beside_backdrop_is_named():
    """ariamodal, ariamodal-scrollbar (F3: `spans` is measured against clientWidth, so the scrollbar page also spans):
    backdrop BESIDE the one shown aria-modal dialog (R5)."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(21, "Spring sale", modal=True, close="×"))
    assert cover(nodes, 20, spans=True, shown={21}) == ('dialog "Spring sale"', 22)


def test_frame_modal_inside_an_iframe_tree():
    """frame-modal: the frame's own tree (RootWebArea of about:srcdoc), backdrop wrapping a dialog (R3)."""
    nodes = [n(1, "RootWebArea", "", [3, 20]), n(3, "paragraph", "", [10], parent=1), link(10, parent=3),
             *generic(20, dialog(21, "Frame offer", close="x"), parent=1)]
    assert cover(nodes, 20, spans=True, shown={21}) == ('dialog "Frame offer"', 22)


# ---- negative rows: stay at main's message (None) ------------------------------------------------------------------


def test_sticky_bar_and_invisible_dialog():
    """sticky (r1 V1): unnamed bar (not spanning) + a pre-rendered dialog that is not shown."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(21, "Newsletter signup"))
    assert cover(nodes, 20) is None


def test_form_holding_the_target_is_not_the_cover():
    """form (r1 V3): the overlay is inside the named form that holds the target; R1 cuts the form."""
    nodes = page_of((n(30, "form", "Booking search", [10, 20]), link(10, parent=30), n(20, "generic", "", parent=30)))
    assert cover(nodes, 20) is None
    assert cover(nodes, 20, spans=True) is None


def test_twodialogs_nonmodal_beside_backdrop_given_up():
    """twodialogs (r1 V2): backdrop beside a non-modal dialog, an opacity-0 one first: not named (F2 shape)."""
    nodes = page_of((link(),), dialog(30, "Old promo"), (n(20, "generic", ""),), dialog(40, "Spring sale"))
    assert cover(nodes, 20, spans=True, shown={40}) is None


def test_chatwidget_small_header_and_nonmodal_chat():
    """chatwidget (r2 V5)."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(40, "Chat with us",
                                                                  extra=(n(42, "StaticText", "Need help?"),)))
    assert cover(nodes, 20, shown={40}) is None


@pytest.mark.parametrize("spans", [True, False])
@pytest.mark.parametrize("modal", [False, True])
def test_dialog_holding_the_target_is_never_the_cover(spans, modal):
    """indialog / indialog2 (r2 V6), ariamodal-indialog: a veil (spans) or a tooltip over the target's own dialog.
    Its close ref would discard the agent's work."""
    nodes = page_of((n(5, "heading", "Page"),), dialog(30, "Book a tee time", modal=modal, extra=(link(10),)),
                    (n(20, "generic", ""),))
    assert cover(nodes, 20, spans=spans, shown={30}) is None


def test_iframedialog_other_frames_dialog_not_consulted():
    """iframedialog (r2): the dialog lives in another frame's tree; this frame shows only the Iframe node."""
    nodes = page_of((link(),), (n(20, "generic", ""),), (n(40, "Iframe", ""),))
    assert cover(nodes, 20, shown={40}) is None


def test_zerobox_nonmodal_wrapper_beside_backdrop():
    """zerobox (r2)."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(40, "Members offer",
                                                                  extra=(n(42, "StaticText", "Join now"),)))
    assert cover(nodes, 20, spans=True, shown={40}) is None


def test_offscreen_nonmodal_dialogs_beside_backdrop():
    """offscreen (r2)."""
    nodes = page_of((link(),), dialog(30, "Old promo"), (n(20, "generic", ""),), dialog(40, "Spring sale"))
    assert cover(nodes, 20, spans=True, shown={40}) is None


@pytest.mark.parametrize("modal", [False, True])
def test_penone_hit_is_the_targets_own_wrapper(modal):
    """penone (r3 F1, blocking), ariamodal-penone: the target is pointer-events:none inside a full-height wrapper, so
    the hit node holds the target (R0). The cookie dialog elsewhere is not the cover, modal or not."""
    nodes = page_of(generic(20, (link(),)), dialog(40, "Cookie preferences", modal=modal))
    assert cover(nodes, 20, spans=True, shown={40}) is None


def test_loading_veil_and_nonmodal_chat():
    """loading (r3 F2): full veil holding a "Loading…" text + a non-modal chat at the top z."""
    nodes = page_of((link(),), generic(20, (n(25, "paragraph", "", [26]), n(26, "StaticText", "Loading…", parent=25))),
                    dialog(40, "Chat with us"))
    assert cover(nodes, 20, spans=True, shown={40}) is None


def test_scrollbar_nonmodal_beside_backdrop():
    """scrollbar (r3 F3): non-modal, so given up whatever `spans` says."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(40, "Spring sale"))
    assert cover(nodes, 20, spans=True, shown={40}) is None


def test_ariamodal_small_cover_not_spanning():
    """ariamodal-small-cover: a header covers; an aria-modal dialog is open elsewhere. No `spans` -> not named."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(40, "Sign in", modal=True))
    assert cover(nodes, 20, spans=False, shown={40}) is None


@pytest.mark.parametrize("row", ["ariamodal-drawer", "ariamodal-opacity0"])
def test_ariamodal_not_shown(row):
    """ariamodal-drawer (closed drawer off screen), ariamodal-opacity0 (on screen at opacity 0): not in `shown`."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(40, "Menu", modal=True))
    assert cover(nodes, 20, spans=True, shown=()) is None


def test_ariamodal_two_shown_is_ambiguous():
    """ariamodal-two: two shown aria-modal dialogs -> not exactly one -> main's message."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(40, "Spring sale", modal=True),
                    dialog(50, "Newsletter", modal=True))
    assert cover(nodes, 20, spans=True, shown={40, 50}) is None


def test_two_dialogs_inside_a_backdrop_is_ambiguous():
    """R3 needs exactly one shown dialog inside the spanning hit node."""
    nodes = page_of((link(),), generic(20, dialog(21, "A"), dialog(31, "B")))
    assert cover(nodes, 20, spans=True, shown={21, 31}) is None


def test_header_popover_dialog_inside_a_small_header():
    """header-popover: the unnamed header contains a named non-modal dialog far from the link; the header does not
    span the viewport, so the dialog inside it is not the cover."""
    nodes = page_of((link(),), generic(20, dialog(40, "Search", extra=(n(42, "textbox", "Query"),))))
    assert cover(nodes, 20, spans=False, shown={40}) is None


def test_hit_or_target_without_an_ax_node():
    """R0: the hit (a pseudo-element, #124) or the target has no AX node -> main's message."""
    nodes = page_of((link(),), (n(20, "generic", ""),), dialog(40, "Spring sale", modal=True))
    assert cover(nodes, 999, spans=True, shown={40}) is None
    assert cover(nodes, 20, target=998, spans=True, shown={40}) is None


def test_unnamed_cover_and_nothing_else_is_none():
    assert cover(page_of((link(),), (n(20, "generic", ""),)), 20, spans=True) is None


def test_ignored_dialog_never_named():
    """An aria-hidden (ignored) dialog is not rendered."""
    nodes = page_of((link(),), generic(20, (n(21, "dialog", "Old promo", ignored=True),)))
    assert cover(nodes, 20, spans=True, shown={21}) is None
    assert cover(nodes, 21) is None


# ---- close control and label ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["×", "✕", "✖", "✗", "X", "x", "Close dialog", "close", "Dismiss", "No thanks",
                                  "No, thanks", "Not now", "Maybe later"])
def test_close_names(name):
    nodes = page_of((link(),), dialog(21, "Promo", close=name))
    assert cover(nodes, 21) == ('dialog "Promo"', 22)


@pytest.mark.parametrize("name", ["Closed Mondays", "Subscribe", "Next", "Disclosed"])
def test_not_close_names(name):
    nodes = page_of((link(),), dialog(21, "Promo", close=name))
    assert cover(nodes, 21) == ('dialog "Promo"', None)


def test_close_link_counts_and_ignored_close_skipped():
    nodes = page_of((link(),), (n(21, "dialog", "Promo", [25, 26]), n(25, "button", "Close", parent=21, ignored=True),
                                n(26, "link", "No thanks", parent=21)))
    assert cover(nodes, 21) == ('dialog "Promo"', 26)


@pytest.mark.parametrize("name", ["Close modal", "Close this dialog", "Dismiss notification", "Close  the   pop-up"])
def test_close_names_naming_what_they_close(name):
    nodes = page_of((link(),), dialog(21, "Promo", close=name))
    assert cover(nodes, 21) == ('dialog "Promo"', 22)


@pytest.mark.parametrize("name", ["Close account", "Close without saving", "Dismiss and delete", "Close my account",
                                  "Dismiss all notifications and delete them"])
def test_destructive_names_containing_close_are_not_close(name):
    """close-account (rH-verifier V1): a name that merely contains "close"/"dismiss" may run a destructive action."""
    nodes = page_of((link(),), dialog(21, "Promo", close=name))
    assert cover(nodes, 21) == ('dialog "Promo"', None)


def test_destructive_close_named_button_skipped_for_the_real_close():
    """close-account (rH-verifier V1): "Close account" comes first; the dismiss control after it is the close ref."""
    nodes = page_of((link(),), (n(21, "dialog", "Account settings", [25, 26]),
                                n(25, "button", "Close account", parent=21), n(26, "button", "Close", parent=21)))
    assert cover(nodes, 21) == ('dialog "Account settings"', 26)


def test_long_name_shortened_and_whitespace_collapsed():
    nodes = page_of((link(),), dialog(21, "Big\n  sale " + "x" * 200))
    label, close = cover(nodes, 21)
    assert label.startswith('dialog "Big sale xxx') and label.endswith('…"') and len(label) == len('dialog ""') + 60
    assert close == 22


# ---- Tab.cover: the error line, with the ref the snapshot printed ------------------------------------------------


class FakeCDP:
    """Hit test lands on backdrop 20 over target 10; the AX tree is the `modal` row; the dialog's box is on screen."""

    def __init__(self, nodes, spans=True, seen=""):
        self.nodes, self.spans, self.seen, self.sent = nodes, spans, seen, []

    async def send(self, method, params=None, session_id=None, **kw):
        self.sent.append(method)
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj{params['backendNodeId']}"}}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 20, "frameId": "T"}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": self.nodes}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 800, "clientHeight": 600, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            return {"quads": [[100, 100, 400, 100, 400, 300, 100, 300]]}
        if method == "Runtime.evaluate":  # a frame's scroll offset
            return {"result": {"value": [0, 0]}}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            if fn == page.COVER_JS:
                return {"result": {"value": "covered by div"}}
            if fn == page.SPANS_JS:
                return {"result": {"value": self.spans}}
            if fn == page.SEEN_JS:
                return {"result": {"value": self.seen}}
        raise AssertionError((method, params))


MODAL = page_of((link(),), generic(20, dialog(21, "2027 Links Card")))


def test_tab_cover_names_the_dialog_and_its_close_ref():
    tab = Tab(FakeCDP(MODAL), "T", "S")
    assert asyncio.run(tab.cover(10, 50, 50)) == 'covered by dialog "2027 Links Card" (close: e22)'


def test_tab_cover_in_a_frame_gives_the_frame_ref():
    """The close ref is the one `snapshot` printed for that frame: f<key>e<id> (frame-modal row)."""
    parent = Tab(FakeCDP(MODAL), "P", "S")
    parent.cover = lambda *a: asyncio.sleep(0, "")  # the <iframe> itself is not covered
    tab = Tab(FakeCDP(MODAL), "T", "S", parent=parent, owner=99, oopif=True, key=3)
    tab.origin = lambda: asyncio.sleep(0, [0, 0])
    assert asyncio.run(tab.cover(10, 50, 50)) == 'covered by dialog "2027 Links Card" (close: f3e22)'


def test_tab_cover_keeps_mains_message_when_unsure():
    assert asyncio.run(Tab(FakeCDP(MODAL, spans=False), "T", "S").cover(10, 50, 50)) == "covered by div"


def test_tab_cover_drops_a_transparent_dialog():
    """ariamodal-opacity0 / a hidden dialog: on screen by its box, but SEEN_JS says a person cannot see it."""
    assert asyncio.run(Tab(FakeCDP(MODAL, seen="hidden"), "T", "S").cover(10, 50, 50)) == "covered by div"


def test_tab_cover_reads_no_ax_tree_when_not_covered():
    """The AX read is only on the error path."""
    cdp = FakeCDP(MODAL)
    cdp.send_orig = cdp.send

    async def send(method, params=None, **kw):
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 10, "frameId": "T"}
        return await cdp.send_orig(method, params, **kw)
    cdp.send = send
    assert asyncio.run(Tab(cdp, "T", "S").cover(10, 50, 50)) == ""
    assert "Accessibility.getFullAXTree" not in cdp.sent


def test_on_screen_seen_judges_the_element_it_measured():
    """zerobox shape: a 0x0 dialog wrapper is judged by its first descendant with area, so SEEN_JS (opacity,
    visibility) runs on that descendant, not on the wrapper. Without `seen`, on_screen is unchanged (no SEEN_JS)."""
    quads = {40: [10, 10, 10, 10, 10, 10, 10, 10], 41: [100, 100, 400, 100, 400, 300, 100, 300]}
    ran = []

    class Fake(FakeCDP):
        async def send(self, method, params=None, session_id=None, **kw):
            if method == "DOM.getContentQuads":
                return {"quads": [quads[params["backendNodeId"]]]}
            if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.SEEN_JS:
                ran.append(params["objectId"])
            return await super().send(method, params, session_id, **kw)

    assert asyncio.run(Tab(Fake(MODAL, seen=""), "T", "S").on_screen({40: [41]}, seen=True)) == {40}
    assert ran == ["obj41"]
    assert asyncio.run(Tab(Fake(MODAL, seen="hidden"), "T", "S").on_screen({40: [41]}, seen=True)) == set()
    ran.clear()
    assert asyncio.run(Tab(Fake(MODAL, seen="hidden"), "T", "S").on_screen({40: [41]})) == {40} and ran == []


def test_tab_cover_keeps_mains_message_when_the_cover_cannot_be_read():
    """#151: a CDP call that fails while `name_cover` reads the cover (one that left the page after the hit test, as a
    toast does) keeps main's `covered by <tag>`. A CDPError out of `cover` reaches the agent as `stale ref`, blaming
    its valid ref."""
    class Gone(FakeCDP):
        async def send(self, method, params=None, session_id=None, **kw):
            if method == "Accessibility.getFullAXTree":
                raise CDPError("Accessibility.getFullAXTree failed")
            return await super().send(method, params, session_id, **kw)

    assert asyncio.run(Tab(Gone(MODAL), "T", "S").cover(10, 50, 50)) == "covered by div"
