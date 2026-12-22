"""page.format_snapshot from a fixture AX tree, page.detect_challenge.
DESIGN-abx.md v2.1 `abx snapshot`, "Challenge / block detection"."""
import re

from abx import page

URL = "https://example.com/tee"
TITLE = "Tee Times"


def n(nid, role, name="", backend=None, children=(), ignored=False, url=None, parent=None):
    node = {"nodeId": str(nid), "ignored": ignored, "role": {"type": "role", "value": role},
            "childIds": [str(c) for c in children]}
    if name is not None:
        node["name"] = {"type": "computedString", "value": name}
    if backend is not None:
        node["backendDOMNodeId"] = backend
    if parent is not None:
        node["parentId"] = str(parent)
    if url is not None:
        node["properties"] = [{"name": "focusable", "value": {"type": "booleanOrUndefined", "value": True}},
                              {"name": "url", "value": {"type": "string", "value": url}}]
    if ignored:
        node["ignoredReasons"] = [{"name": "uninteresting", "value": {"type": "boolean", "value": True}}]
    return node


def fixture():
    """Shaped like a real Accessibility.getFullAXTree result (flat list, childIds, parentId)."""
    nodes = [
        n(1, "RootWebArea", TITLE, 1, [2]),
        n(2, "none", "", 2, [3, 6, 10, 20, 30, 40, 50, 60, 70], ignored=True, parent=1),
        n(3, "heading", "Book a tee time", 30, [4], parent=2),
        n(4, "StaticText", "Book a tee time", 31, [5], parent=3),
        n(5, "InlineTextBox", "Book a tee time", 31, [], parent=4),
        n(6, "navigation", "Main", 35, [7], parent=2),
        n(7, "list", "", 36, [8], parent=6),
        n(8, "listitem", "", 37, [9], parent=7),
        n(9, "link", "Home", 38, [], url="https://example.com/", parent=8),
        n(10, "generic", "", 40, [11, 13], parent=2),
        n(11, "link", "Book Now", 41, [12], url="https://example.com/book", parent=10),
        n(12, "StaticText", "Book Now", 42, [], parent=11),
        n(13, "generic", "", 43, [14], parent=10),
        n(14, "button", "Search", 44, [15], parent=13),
        n(15, "StaticText", "Search", 45, [], parent=14),
        n(20, "paragraph", "", 50, [21], parent=2),
        n(21, "StaticText", "Select a date below.", 51, [], parent=20),
        n(30, "textbox", "Date", 60, [], parent=2),
        n(40, "generic", "", 70, [41, 42], ignored=True, parent=2),
        n(41, "button", "Inside ignored wrapper", 71, [], parent=40),
        n(42, "button", "Ghost", 72, [], ignored=True, parent=40),
        n(50, "listbox", "Times", 100, [51], parent=2),
        n(51, "generic", "", 101, [52, 53], parent=50),
        n(52, "option", "7:00 AM", 102, [], parent=51),
        n(53, "option", "7:10 AM", 103, [], parent=51),
        n(60, "button", "Next\n   day", 110, [], parent=2),
        n(70, "checkbox", "", 120, [], parent=2),
    ]
    return nodes


LINE = re.compile(r'^( *)- (\S+) "(.*)" \[e(\d+)\](?: -> (\S+))?$')


def lines(out):
    return out.split("\n")


def find(out, role, name):
    hits = []
    for ln in lines(out)[1:]:
        m = LINE.match(ln)
        if m and m.group(2) == role and m.group(3) == name:
            hits.append(m)
    return hits


def test_header_line():
    out = page.format_snapshot(fixture(), URL, TITLE)
    assert lines(out)[0] == f"{URL} · {TITLE}"


def test_interactive_lines_with_backend_refs():
    out = page.format_snapshot(fixture(), URL, TITLE)
    for role, name, ref in [("heading", "Book a tee time", 30), ("button", "Search", 44), ("textbox", "Date", 60),
                            ("listbox", "Times", 100), ("option", "7:00 AM", 102), ("checkbox", "", 120)]:
        h = find(out, role, name)
        assert len(h) == 1, (role, name, out)
        assert h[0].group(4) == str(ref)


def test_links_carry_url():
    out = page.format_snapshot(fixture(), URL, TITLE)
    h = find(out, "link", "Book Now")
    assert len(h) == 1 and h[0].group(4) == "41" and h[0].group(5) == "https://example.com/book"
    assert find(out, "link", "Home")[0].group(5) == "https://example.com/"


def test_named_static_text_kept_but_not_duplicated_inside_controls():
    out = page.format_snapshot(fixture(), URL, TITLE)
    assert sum('"Select a date below."' in ln for ln in lines(out)) == 1
    assert sum('"Book a tee time"' in ln for ln in lines(out)) == 1
    assert sum('"Book Now"' in ln for ln in lines(out)) == 1
    assert sum('"Search"' in ln for ln in lines(out)) == 1
    assert "InlineTextBox" not in out


def test_ignored_nodes_skipped_but_children_walked():
    out = page.format_snapshot(fixture(), URL, TITLE)
    assert len(find(out, "button", "Inside ignored wrapper")) == 1
    assert "Ghost" not in out


def test_generic_wrappers_collapsed_and_indent_by_kept_ancestors():
    out = page.format_snapshot(fixture(), URL, TITLE)
    body = lines(out)[1:]
    assert not any(re.search(r"- (generic|none|RootWebArea|paragraph|list|listitem) ", ln) for ln in body)
    assert all(LINE.match(ln) or not ln.strip().startswith("- ") for ln in body)
    lb = find(out, "listbox", "Times")[0]
    opt = find(out, "option", "7:00 AM")[0]
    assert len(opt.group(1)) == len(lb.group(1)) + 2, "option is one kept level below listbox"
    # wrappers (generic, ignored none, navigation/list/listitem in default mode) add no indent
    assert find(out, "button", "Search")[0].group(1) == ""
    assert find(out, "link", "Home")[0].group(1) == ""
    assert "navigation" not in out


def test_name_whitespace_collapsed():
    out = page.format_snapshot(fixture(), URL, TITLE)
    assert len(find(out, "button", "Next day")) == 1


def test_all_mode_keeps_named_non_interactive_nodes():
    out = page.format_snapshot(fixture(), URL, TITLE, all_nodes=True)
    assert len(find(out, "navigation", "Main")) == 1
    assert len(find(out, "button", "Search")) == 1
    assert "Ghost" not in out
    assert not re.search(r"- generic \"\"", out)
    nav = find(out, "navigation", "Main")[0]
    home = find(out, "link", "Home")[0]
    assert len(home.group(1)) > len(nav.group(1))


def big_fixture(k=2000):
    kids = list(range(10, 10 + k))
    nodes = [n(1, "RootWebArea", "Big", 1, [2]), n(2, "generic", "", 2, kids, parent=1)]
    nodes += [n(i, "button", f"Button number {i}", 1000 + i, [], parent=2) for i in kids]
    return nodes


def test_truncation_note_and_line_boundary():
    full = page.format_snapshot(big_fixture(), URL, "Big", max_chars=10_000_000)
    assert "truncat" not in full.lower()
    out = page.format_snapshot(big_fixture(), URL, "Big", max_chars=500)
    ls = lines(out)
    assert "truncat" in ls[-1].lower()
    kept = ls[:-1]
    assert len("\n".join(kept)) <= 500
    assert kept == lines(full)[:len(kept)], "kept part is a whole-line prefix of the full output"
    assert len(kept) >= 3


def test_default_cap_is_12000():
    out = page.format_snapshot(big_fixture(), URL, "Big")
    ls = lines(out)
    assert "truncat" in ls[-1].lower()
    assert len("\n".join(ls[:-1])) <= 12000
    assert "truncat" not in page.format_snapshot(fixture(), URL, TITLE).lower()


# ---- --find (#107) ------------------------------------------------------------
def test_find_keeps_matches_with_ancestors_and_header():
    full = page.format_snapshot(fixture(), URL, TITLE)
    out = page.format_snapshot(fixture(), URL, TITLE, find="7:10")
    assert lines(out) == [f"{URL} · {TITLE}"] + [ln for ln in lines(full) if '"Times"' in ln or '"7:10 AM"' in ln]
    assert find(out, "option", "7:10 AM")[0].group(1) == find(full, "option", "7:10 AM")[0].group(1), "indent kept"
    assert "7:00 AM" not in out and "Search" not in out


def test_find_is_case_insensitive_on_name_and_role():
    out = page.format_snapshot(fixture(), URL, TITLE, find="BOOK NOW")
    h = find(out, "link", "Book Now")
    assert len(h) == 1 and h[0].group(4) == "41" and h[0].group(5) == "https://example.com/book", "ref and url kept"
    out = page.format_snapshot(fixture(), URL, TITLE, find="Option")
    assert len(find(out, "option", "7:00 AM")) == 1 and len(find(out, "option", "7:10 AM")) == 1
    assert len(find(out, "listbox", "Times")) == 1, "ancestor of the matches"
    assert len(lines(out)) == 4


def test_find_lines_are_identical_to_full_outline_lines():
    full = lines(page.format_snapshot(fixture(), URL, TITLE, all_nodes=True))
    for needle in ["a", "button", "e", "home", "date"]:
        out = lines(page.format_snapshot(fixture(), URL, TITLE, all_nodes=True, find=needle))
        assert len(out) > 1, needle
        it = iter(full)
        assert all(ln in it for ln in out), f"{needle}: lines are an in-order subset of the full outline"


def test_find_does_not_match_refs_or_urls():
    assert "Home" not in page.format_snapshot(fixture(), URL, TITLE, find="example.com/")
    assert "Search" not in page.format_snapshot(fixture(), URL, TITLE, find="e44")


def test_find_no_match_says_so():
    out = page.format_snapshot(fixture(), URL, TITLE, find="Close modal")
    ls = lines(out)
    assert ls[0] == f"{URL} · {TITLE}"
    assert len(ls) == 2 and "Close modal" in ls[1] and not LINE.match(ls[1])


def test_find_respects_all_mode():
    assert "navigation" not in page.format_snapshot(fixture(), URL, TITLE, find="main")
    out = page.format_snapshot(fixture(), URL, TITLE, all_nodes=True, find="home")
    assert len(find(out, "navigation", "Main")) == 1 and len(find(out, "link", "Home")) == 1


def test_find_reaches_past_the_default_cap():
    """The baylands case: the element sits near the end of a page whose full outline is far over 12000 chars."""
    out = page.format_snapshot(big_fixture(), URL, "Big", find="button number 2009")
    assert "truncat" not in out.lower()
    assert len(find(out, "button", "Button number 2009")) == 1
    assert find(out, "button", "Button number 2009")[0].group(4) == "3009"
    assert len(lines(out)) == 2


def test_find_output_still_capped():
    out = page.format_snapshot(big_fixture(), URL, "Big", find="button", max_chars=500)
    ls = lines(out)
    assert "truncat" in ls[-1].lower() and len("\n".join(ls[:-1])) <= 500


def test_cli_snapshot_find_filters_and_saves_snapshot_state(tmp_path):
    import asyncio
    from abx import cli

    class FakeTab:
        target_id = "T1"

        async def send(self, method, params=None, **kw):
            assert method == "Accessibility.getFullAXTree"
            return {"nodes": fixture()}

        async def location(self):
            return URL, TITLE

        async def challenge(self):
            return None

        async def read(self, expr, default, wait=5.0):
            assert expr == cli.DOC_JS, expr
            return [1.0, 200]

        async def frame_owners(self):
            return {}

    run = cli.Run(cli.parser().parse_args(["snapshot", "--find", "search"]), {"ABX_HOME": str(tmp_path)})
    run.tab = FakeTab()
    asyncio.run(run.cmd_snapshot())
    assert run.state["snapshot"] == {"targetId": "T1", "doc": 1.0}, "refs printed by --find stay valid"
    out = "\n".join(run.lines)
    assert len(find(out, "button", "Search")) == 1 and "Book Now" not in out
    assert cli.parser().parse_args(["snapshot"]).find is None


# ---- open dialogs first (issue #3) -----------------------------------------
BEHIND = "rest of the page is behind"


def modal_prop():
    return [{"name": "modal", "value": {"type": "boolean", "value": True}}]


def dialog_fixture(k=2000, role="dialog", modal=True, ignored=False):
    """Long page, then a dialog last in the tree (as on Baylands: its close button was cut off by the cap)."""
    nodes = big_fixture(k)
    nodes[1]["childIds"].append("9000")
    d = n(9000, role, "Sign up for offers", 9000, [9001, 9003], ignored=ignored, parent=2)
    if modal:
        d["properties"] = modal_prop()
    nodes += [d,
              n(9001, "heading", "Sign up for offers", 9001, [9002], ignored=ignored, parent=9000),
              n(9002, "StaticText", "Sign up for offers", 9002, [], ignored=ignored, parent=9001),
              n(9003, "button", "Close modal", 9003, [], ignored=ignored, parent=9000)]
    return nodes


def test_open_dialog_listed_right_after_header_and_survives_cap():
    out = page.format_snapshot(dialog_fixture(), URL, "Big", max_chars=2000)
    ls = lines(out)
    assert ls[0] == f"{URL} · Big"
    assert LINE.match(ls[1]).group(2, 3, 4) == ("dialog", "Sign up for offers", "9000"), out[:400]
    assert len(find(out, "button", "Close modal")) == 1, out[:400]
    assert find(out, "button", "Close modal")[0].group(1) == "  ", "dialog contents indented under the dialog"
    i = next(i for i, ln in enumerate(ls) if BEHIND in ln)
    assert i > ls.index(find(out, "button", "Close modal")[0].group(0)), "note comes after the dialog block"
    assert "truncat" in ls[-1].lower() and len("\n".join(ls[:-1])) <= 2000


def test_dialog_contents_not_listed_twice():
    out = page.format_snapshot(dialog_fixture(k=5), URL, "Big")
    assert len(find(out, "button", "Close modal")) == 1
    assert len(find(out, "heading", "Sign up for offers")) == 1
    assert len(find(out, "button", "Button number 10")) == 1
    ls = lines(out)
    assert ls.index(find(out, "button", "Button number 10")[0].group(0)) > next(
        i for i, ln in enumerate(ls) if BEHIND in ln), "the rest of the page follows the note"


def test_aria_modal_hoisted_whatever_its_role():
    out = page.format_snapshot(dialog_fixture(role="generic", modal=True), URL, "Big", max_chars=2000)
    assert LINE.match(lines(out)[1]).group(2, 3) == ("generic", "Sign up for offers"), out[:400]
    assert len(find(out, "button", "Close modal")) == 1
    assert any(BEHIND in ln for ln in lines(out))


def test_non_modal_dialog_stays_in_page_order():
    """show() dialogs, closed off-canvas drawers and plain role=dialog/alertdialog are AX modal=false: nothing is behind
    them, so they keep their DOM place (with their role line) and get no note (r1-verifier V1, r1-review R1)."""
    for role in ["dialog", "alertdialog"]:
        out = page.format_snapshot(dialog_fixture(k=5, role=role, modal=False), URL, "Big")
        ls = lines(out)
        assert LINE.match(ls[1]).group(2) == "button", (role, out[:400])
        d = find(out, role, "Sign up for offers")
        assert len(d) == 1 and ls.index(d[0].group(0)) > ls.index(find(out, "button", "Button number 14")[0].group(0))
        assert len(find(out, "button", "Close modal")) == 1, role
        assert BEHIND not in out, role


def test_closed_drawer_does_not_spend_the_cap():
    """A closed off-canvas drawer (role=dialog, modal=false) with many links, last in the DOM, must not push the page's
    own content out of the default cap (r1-review R1, drawer-budget.txt)."""
    nodes = big_fixture(160)
    nodes[1]["childIds"].append("5000")
    nodes.append(n(5000, "dialog", "Menu drawer", 5000, list(range(5001, 5300)), parent=2))
    nodes += [n(i, "link", f"Category {i}", i, [], url=f"https://shop.example/c/{i}", parent=5000)
              for i in range(5001, 5300)]
    out = page.format_snapshot(nodes, URL, "Shop")
    assert sum('button "Button number' in ln for ln in lines(out)) == 160, out[:400]
    assert BEHIND not in out


def modal_drawer(nid=5000, links=299):
    """A closed drawer that keeps aria-modal=true (AX modal=true) with many links (r2-review R3)."""
    drawer = n(nid, "dialog", "Menu drawer", nid, list(range(nid + 1, nid + 1 + links)), parent=2)
    drawer["properties"] = modal_prop()
    return [drawer] + [n(i, "link", f"Category {i}", i, [], url=f"https://shop.example/c/{i}", parent=nid)
                       for i in range(nid + 1, nid + 1 + links)]


def test_off_screen_modal_stays_in_page_order():
    """A closed drawer that keeps aria-modal=true sits off screen: it is not moved up, gets no note and does not spend
    the cap ahead of the page (r2-review R3, without the half-cap of fix wave 2)."""
    nodes = big_fixture(100)
    nodes[1]["childIds"].append("5000")
    nodes += modal_drawer()
    out = page.format_snapshot(nodes, URL, "Shop", on_screen=set())
    ls = lines(out)
    assert LINE.match(ls[1]).group(2) == "button", out[:400]
    assert BEHIND not in out
    assert sum('button "Button number' in ln for ln in ls) == 100, out[-400:]
    assert len(find(out, "dialog", "Menu drawer")) == 1, "still listed, in its DOM place"


def test_long_modal_on_short_page_is_not_cut():
    """A real modal longer than half the cap on a page that fits the cap is listed whole (r3-review R3-1)."""
    nodes = big_fixture(5)
    nodes[1]["childIds"].append("9000")
    opts = list(range(9010, 9160))
    nodes += [dict(n(9000, "dialog", "Store picker", 9000, opts + [9003], parent=2), properties=modal_prop())]
    nodes += [n(i, "button", f"Store number {i} on the long high street", i, [], parent=9000) for i in opts]
    nodes += [n(9003, "button", "Close modal", 9003, [], parent=9000)]
    out = page.format_snapshot(nodes, URL, "Big", on_screen={9000})
    assert 12000 // 2 < len(out) <= 12000, len(out)
    assert "truncat" not in out.lower()
    assert len(find(out, "button", "Close modal")) == 1
    assert LINE.match(lines(out)[1]).group(2, 3) == ("dialog", "Store picker")


def test_open_modal_first_when_closed_modal_drawer_comes_earlier():
    """#40: a closed aria-modal drawer early in the DOM (off screen) does not crowd out the open modal after it."""
    nodes = dialog_fixture(k=150)
    nodes[1]["childIds"].insert(0, "5000")
    nodes += modal_drawer()
    for cap in (12000, 4000):
        out = page.format_snapshot(nodes, URL, "Big", max_chars=cap, on_screen={9000})
        ls = lines(out)
        assert LINE.match(ls[1]).group(2, 3) == ("dialog", "Sign up for offers"), (cap, out[:400])
        assert len(find(out, "button", "Close modal")) == 1, cap
        assert BEHIND in ls[4], (cap, ls[:6])
        assert "Menu drawer" not in "\n".join(ls[:4]), cap


def test_find_keeps_the_moved_block_and_note():
    out = page.format_snapshot(dialog_fixture(k=5), URL, "Big", find="close modal")
    assert lines(out)[1:] == [find(out, "dialog", "Sign up for offers")[0].group(0),
                              find(out, "button", "Close modal")[0].group(0), page.BEHIND_NOTE], out
    out = page.format_snapshot(dialog_fixture(k=5), URL, "Big", find="Button number 12")
    assert BEHIND not in out and len(find(out, "button", "Button number 12")) == 1, out


def test_tab_on_screen_keeps_boxes_that_overlap_the_viewport():
    import asyncio
    quads = {1: [0, 0, 300, 0, 300, 200, 0, 200],            # open modal at the top left
             2: [-420, 0, -20, 0, -20, 900, -420, 900],      # drawer moved off to the left (translateX(-110%))
             3: [100, 900, 300, 900, 300, 1000, 100, 1000],  # below the fold
             4: None}                                        # no box

    class FakeCDP:
        async def send(self, method, params=None, session_id=None, **kw):
            if method == "Page.getLayoutMetrics":
                return {"cssVisualViewport": {"clientWidth": 800, "clientHeight": 600, "pageX": 0, "pageY": 0}}
            assert method == "DOM.getContentQuads", method
            q = quads[params["backendNodeId"]]
            return {"quads": [q] if q else []}

    assert asyncio.run(page.Tab(FakeCDP(), "T", "S").on_screen([1, 2, 3, 4])) == {1}


def test_cli_snapshot_moves_only_modals_on_screen(tmp_path):
    import asyncio
    from abx import cli

    nodes = dialog_fixture(k=5)
    nodes[1]["childIds"].insert(0, "5000")
    nodes += modal_drawer(links=3)
    asked = []

    class FakeTab:
        target_id = "T1"

        async def send(self, method, params=None, **kw):
            assert method == "Accessibility.getFullAXTree"
            return {"nodes": nodes}

        async def on_screen(self, ids):
            asked.append(sorted(ids))
            return {9000}

        async def location(self):
            return URL, "Big"

        async def challenge(self):
            return None

        async def read(self, expr, default, wait=5.0):
            assert expr == cli.DOC_JS, expr
            return [1.0, 200]

        async def frame_owners(self):
            return {}

    run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path)})
    run.tab = FakeTab()
    asyncio.run(run.cmd_snapshot())
    ls = lines("\n".join(run.lines))
    assert asked == [[5000, 9000]]
    assert LINE.match(ls[1]).group(2, 3) == ("dialog", "Sign up for offers") and BEHIND in ls[4], ls[:6]
    drawer = find("\n".join(ls), "dialog", "Menu drawer")
    assert len(drawer) == 1 and ls.index(drawer[0].group(0)) > 4, "the off-screen drawer stays in the page"


def test_nested_dialog_keeps_its_role_line():
    """A dialog inside a hoisted dialog is listed under it, with its own line (r1-verifier V2)."""
    nodes = dialog_fixture(k=5)
    nodes[-4]["childIds"].append("9010")  # the outer dialog (9000)
    nodes += [n(9010, "alertdialog", "Inner confirm", 9010, [9011], parent=9000),
              n(9011, "button", "Inner OK", 9011, [], parent=9010)]
    out = page.format_snapshot(nodes, URL, "Big")
    inner = find(out, "alertdialog", "Inner confirm")
    assert len(inner) == 1 and inner[0].group(1) == "  ", out[:400]
    assert find(out, "button", "Inner OK")[0].group(1) == "    ", out[:400]


def test_hidden_dialog_not_hoisted():
    out = page.format_snapshot(dialog_fixture(ignored=True), URL, "Big", max_chars=2000)
    assert "Close modal" not in out
    assert BEHIND not in out


def test_no_dialog_no_note():
    assert BEHIND not in page.format_snapshot(fixture(), URL, TITLE)
    assert BEHIND not in page.format_snapshot(big_fixture(), URL, "Big")


# ---- challenge detection ----------------------------------------------------
def test_block_page_titles():
    for t in ["Just a moment...", "Attention Required! | Cloudflare", "Access denied", "Pardon Our Interruption"]:
        assert page.detect_challenge(t, [])
    assert page.detect_challenge("Tee Times - Baylands Golf Links", []) is None


def test_a_title_that_only_mentions_a_block_phrase_is_not_a_block_page():
    for t in ["mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow",
              "Git push: Access denied · Issue #42 · acme/tool",
              "Jury duty: Attention Required for all summoned residents"]:
        assert page.detect_challenge(t, []) is None, t


def test_akamai_and_perimeterx_block_titles():
    for t in ["Access Denied", "Access to this page has been denied."]:
        kind = page.detect_challenge(t, [])
        assert isinstance(kind, str) and kind.startswith("block page"), t


def test_cloudflare_access_denied_with_its_site_suffix():
    kind = page.detect_challenge("Access denied | shop.test used Cloudflare to restrict access", [])
    assert isinstance(kind, str) and kind.startswith("block page")


def test_a_site_page_titled_access_denied_then_its_name_is_not_a_block_page():
    for t in ["Access Denied | Example Docs", "Access denied | Troubleshooting sign-in | Example Help Center"]:
        assert page.detect_challenge(t, []) is None, t


def test_visible_vendor_iframes_trigger():
    for src in ["https://challenges.cloudflare.com/cdn-cgi/challenge-platform/h/b/turnstile/if/ov2/av0/rcv/x",
                "https://www.google.com/recaptcha/api2/anchor?k=x", "https://www.recaptcha.net/recaptcha/api2/bframe",
                "https://newassets.hcaptcha.com/captcha/v1/abc/static/hcaptcha.html",
                "https://geo.captcha-delivery.com/captcha/?initialCid=x", "https://client.px-cdn.net/PXabc/main.min.js"]:
        kind = page.detect_challenge("Booking", [{"src": src, "width": 300, "height": 80}])
        assert isinstance(kind, str) and kind, src


def test_invisible_cloudflare_jsd_iframe_does_not_trigger():
    frames = [{"src": "https://challenges.cloudflare.com/cdn-cgi/challenge-platform/h/g/jsd/r/x", "width": 1,
               "height": 1},
              {"src": "https://www.google.com/recaptcha/api2/anchor?k=x&size=invisible", "width": 0, "height": 0},
              {"src": "https://www.youtube.com/embed/abc", "width": 560, "height": 315}]
    assert page.detect_challenge("Tee Times", frames) is None


# ---- issue #105: field values and states ------------------------------------------------------------------------
# ax_fields.json: Accessibility.getFullAXTree of stealth-check/www/fields.html, captured from real Chrome (headless,
# throwaway profile; evidence/issues/105-snapshot-values/r1-coder/ax-capture.json).
def fields():
    import json
    from pathlib import Path
    return json.loads((Path(__file__).parent / "ax_fields.json").read_text())


def line_for(out, role, name):
    """The one snapshot line for `role "name"`, without its indentation."""
    hits = [ln.strip() for ln in lines(out)[1:] if ln.strip().startswith(f'- {role} "{name}"')]
    assert len(hits) == 1, (role, name, hits)
    return hits[0]


def backend(nodes, role, name):
    ids = [x["backendDOMNodeId"] for x in nodes if x.get("role", {}).get("value") == role
           and x.get("name", {}).get("value") == name and not x.get("ignored")]
    assert len(ids) == 1, (role, name, ids)
    return ids[0]


def test_values_and_states_from_real_chrome_tree():
    nodes = fields()
    out = page.format_snapshot(nodes, URL, "fields")
    want = {
        ("textbox", "Date"): '= "12/07/2026"',
        ("textbox", "Empty box"): None,
        ("textbox", "Notes"): '= "line one line two"',  # whitespace runs collapsed, like names
        ("textbox", "Focus box"): '= "typed" (focused)',
        ("checkbox", "Twilight"): "(checked)",
        ("checkbox", "Early bird"): None,  # unchecked: nothing appended
        ("checkbox", "Some options"): "(mixed)",
        ("radio", "2 players"): "(checked)",
        ("radio", "4 players"): None,
        ("combobox", "Course"): '= "South"',
        ("button", "Menu"): "(expanded)",
        ("button", "More"): None,  # collapsed: nothing appended
        ("button", "Book now"): "(disabled)",
        ("button", "Search"): None,
        ("button", "Mute"): "(pressed)",
        ("slider", "Volume"): '= "3"',
        ("option", "7:10 AM"): "(selected)",
        ("option", "7:00 AM"): None,
        ("option", "South"): "(selected)",
        ("option", "North"): None,
    }
    for (role, name), extra in want.items():
        ref = f"[e{backend(nodes, role, name)}]"
        assert line_for(out, role, name) == " ".join(p for p in (f'- {role} "{name}"', extra, ref) if p), (role, name)
    link = line_for(out, "link", "Page two")
    assert link == f'- link "Page two" [e{backend(nodes, "link", "Page two")}] -> http://127.0.0.1:8761/page2.html'


def test_password_value_stays_masked():
    out = page.format_snapshot(fields(), URL, "fields")
    assert "hunter2" not in out
    assert line_for(out, "textbox", "Password").startswith('- textbox "Password" = "•••••••" [')


def prop(name, typ, value):
    return {"name": name, "value": {"type": typ, "value": value}}


def test_states_combine_in_fixed_order():
    node = n(2, "checkbox", "Agree", 9, parent=1)
    node["properties"] = [prop("focused", "booleanOrUndefined", True), prop("disabled", "boolean", True),
                          prop("checked", "tristate", "true"), prop("focusable", "booleanOrUndefined", True),
                          prop("invalid", "token", "false")]
    out = page.format_snapshot([n(1, "RootWebArea", "T", 1, [2]), node], URL, TITLE)
    assert lines(out)[1] == '- checkbox "Agree" (checked, disabled, focused) [e9]'


def test_false_states_print_nothing():
    node = n(2, "button", "Go", 9, parent=1)
    node["properties"] = [prop("disabled", "boolean", False), prop("expanded", "booleanOrUndefined", False),
                          prop("focused", "booleanOrUndefined", False), prop("pressed", "tristate", "false"),
                          prop("selected", "booleanOrUndefined", False), prop("checked", "tristate", "false")]
    out = page.format_snapshot([n(1, "RootWebArea", "T", 1, [2]), node], URL, TITLE)
    assert lines(out)[1] == '- button "Go" [e9]'


def test_read_only_field_is_marked():
    """#164: `type` refuses a read-only field; the snapshot says so first (Chrome's AX `readonly` property)."""
    node = n(2, "textbox", "Readonly field", 3, parent=1)
    node["value"] = {"type": "string", "value": "fixed"}
    node["properties"] = [prop("readonly", "boolean", True), prop("editable", "token", "plaintext")]
    out = page.format_snapshot([n(1, "RootWebArea", "T", 1, [2]), node], URL, TITLE)
    assert lines(out)[1] == '- textbox "Readonly field" = "fixed" (readonly) [e3]'


def test_required_and_invalid_fields_are_marked():
    """#274: a submit Chrome refuses leaves the page where it was; the snapshot says which fields stopped it. Shapes as
    Chrome gives them on stealth-check/www/required.html: `required` is a boolean, `invalid` a token whose default is
    "false"; a required checkbox carries only `invalid`."""
    name = n(2, "textbox", "Name", 3, parent=1)
    name["properties"] = [prop("invalid", "token", "false"), prop("required", "boolean", True)]
    agree = n(3, "checkbox", "I agree", 4, parent=1)
    agree["properties"] = [prop("invalid", "token", "true")]
    phone = n(4, "textbox", "Phone", 5, parent=1)
    phone["properties"] = [prop("invalid", "token", "false"), prop("required", "boolean", False)]
    out = page.format_snapshot([n(1, "RootWebArea", "T", 1, [2, 3, 4]), name, agree, phone], URL, TITLE)
    assert lines(out)[1:] == ['- textbox "Name" (required) [e3]', '- checkbox "I agree" (invalid) [e4]',
                              '- textbox "Phone" [e5]']


def test_required_and_invalid_come_before_focused():
    node = n(2, "textbox", "Email", 3, parent=1)
    node["value"] = {"type": "string", "value": "abc"}
    node["properties"] = [prop("focused", "booleanOrUndefined", True), prop("invalid", "token", "true"),
                          prop("required", "boolean", True)]
    out = page.format_snapshot([n(1, "RootWebArea", "T", 1, [2]), node], URL, TITLE)
    assert lines(out)[1] == '- textbox "Email" = "abc" (required, invalid, focused) [e3]'


def test_long_value_is_cut():
    node = n(2, "textbox", "Comment", 9, parent=1)
    node["value"] = {"type": "string", "value": "word " * 100}
    out = page.format_snapshot([n(1, "RootWebArea", "T", 1, [2]), node], URL, TITLE)
    ln = lines(out)[1]
    assert ln.startswith('- textbox "Comment" = "word word') and ln.endswith('…" [e9]')
    assert len(ln) < 160


def test_find_keeps_value_and_state():
    out = page.format_snapshot(fields(), URL, "fields", find="Twilight")
    assert any(ln.startswith('- checkbox "Twilight" (checked) [e') for ln in lines(out)[1:])


def test_existing_fixture_lines_unchanged():
    """The fixture tree carries no value or state: every line keeps the old shape."""
    for ln in lines(page.format_snapshot(fixture(), URL, TITLE, all_nodes=True))[1:]:
        assert LINE.match(ln), ln


def test_tab_on_screen_keeps_a_zero_area_modal_box():
    """Headless UI shape (V4-1): the aria-modal element is a relative wrapper whose children are position:fixed, so
    its own box has zero height and sits at the end of a long page. Its content is on screen; only a box with area
    lying wholly outside the viewport (a drawer moved off) is left in page order."""
    import asyncio
    quads = {1: [16, 3080, 1169, 3080, 1169, 3080, 16, 3080],  # zero height, far below the fold
             2: [-420, 0, -20, 0, -20, 900, -420, 900]}        # drawer moved off to the left

    class FakeCDP:
        async def send(self, method, params=None, session_id=None, **kw):
            if method == "Page.getLayoutMetrics":
                return {"cssVisualViewport": {"clientWidth": 800, "clientHeight": 600, "pageX": 0, "pageY": 0}}
            assert method == "DOM.getContentQuads", method
            return {"quads": [quads[params["backendNodeId"]]]}

    assert asyncio.run(page.Tab(FakeCDP(), "T", "S").on_screen([1, 2])) == {1}


def test_modal_ids_lists_each_modals_descendants_in_dom_order():
    nodes = dialog_fixture(k=3)
    nodes[-4]["childIds"].insert(0, "9100")  # an ignored wrapper (no AX role) holding the heading
    nodes += [n(9100, "generic", None, 9100, [], ignored=True, parent=9000)]
    assert page.modal_ids(nodes) == {9000: [9100, 9001, 9002, 9003]}


def test_tab_on_screen_judges_a_zero_area_modal_by_its_first_descendant_box():
    """V5-1 / RV-2: a closed drawer in the Headless UI shape (zero-area aria-modal wrapper whose position:fixed panel is
    moved off screen) stays in page order; the open Headless modal (fixed panel on screen) is still shown."""
    import asyncio
    zero = [16, 3080, 1169, 3080, 1169, 3080, 16, 3080]  # zero height, far below the fold
    quads = {1: zero, 11: [-380, 0, -20, 0, -20, 600, -380, 600], 12: [10, 10, 40, 10, 40, 40, 10, 40],  # closed
             2: zero, 21: None, 22: zero, 23: [250, 150, 550, 150, 550, 450, 250, 450],              # open
             3: zero, 31: None}                                                                  # nothing measurable

    class FakeCDP:
        async def send(self, method, params=None, session_id=None, **kw):
            if method == "Page.getLayoutMetrics":
                return {"cssVisualViewport": {"clientWidth": 800, "clientHeight": 600, "pageX": 0, "pageY": 0}}
            assert method == "DOM.getContentQuads", method
            q = quads[params["backendNodeId"]]
            return {"quads": [q] if q else []}

    modals = {1: [11, 12], 2: [21, 22, 23], 3: [31]}
    assert asyncio.run(page.Tab(FakeCDP(), "T", "S").on_screen(modals)) == {2, 3}


# ---- issue #178: what tells controls apart ------------------------------------------------------------------------
# ax_roles.json: Accessibility.getFullAXTree of stealth-check/www/roles.html, captured from real Chrome 158 (headless,
# throwaway profile; evidence/issues/178-snapshot-control-states/r1-coder/capture.py).
def roles():
    import json
    from pathlib import Path
    return json.loads((Path(__file__).parent / "ax_roles.json").read_text())


def test_grid_menu_tree_and_summary_list_their_states():
    nodes = roles()
    out = page.format_snapshot(nodes, URL, "roles")
    want = {
        ("gridcell", "8"): "(disabled)",
        ("gridcell", "9"): "(selected)",
        ("gridcell", "10"): None,
        ("menuitemcheckbox", "Show carts"): "(checked)",
        ("menuitemcheckbox", "Show walkers"): None,
        ("menuitemradio", "Sort by price"): None,
        ("menuitemradio", "Sort by time"): "(checked)",
        ("treeitem", "Courses"): None,
        ("treeitem", "Lessons"): "(expanded)",
        ("DisclosureTriangle", "More filters"): None,  # a closed <details>' <summary>
        ("DisclosureTriangle", "Price"): "(expanded)",
    }
    for (role, name), extra in want.items():
        ref = f"[e{backend(nodes, role, name)}]"
        assert line_for(out, role, name) == " ".join(p for p in (f'- {role} "{name}"', extra, ref) if p), (role, name)
        assert not any(ln.strip().startswith(f'- StaticText "{name}" ') for ln in lines(out)[1:]), (role, name)


def test_aria_labelled_link_keeps_its_visible_text_under_it():
    body = lines(page.format_snapshot(roles(), URL, "roles"))[1:]
    for text in ["$45 · 2:30 PM · 4 spots", "$52 · 3:10 PM · 2 spots"]:
        at = [i for i, ln in enumerate(body) if ln.startswith(f'  - StaticText "{text}" [e')]
        assert len(at) == 1 and body[at[0] - 1].startswith('- link "View details" [e'), (text, body)


def test_text_a_controls_line_already_says_is_not_listed_again():
    """The name says it ("Read more" in "Read more about Baylands"; the "×" of a button labelled "Close", a glyph with
    no letter or digit), or the value does: Chrome puts a filled field's text in a StaticText under it, already shown
    as ` = "<value>"`."""
    out = page.format_snapshot(roles(), URL, "roles")
    assert not any(t in ln for ln in lines(out)[1:]
                   for t in ['StaticText "Read more"', 'StaticText "×"', 'StaticText "Hello there"'])
    assert line_for(out, "textbox", "Message").startswith('- textbox "Message" = "Hello there" [')
    texts = [m.group(1) for m in (re.match(r' *- StaticText "(.*)" \[', ln) for ln in lines(
        page.format_snapshot(fields(), URL, "fields"))) if m]
    assert texts == ["Date", "Empty box", "Password", "Notes", "Course"], "only the labels; no field's value"


def test_text_under_a_control_is_judged_by_the_nearest_one():
    nodes = [n(1, "RootWebArea", "T", 1, [2]), n(2, "link", "View details", 2, [3, 5], parent=1),
             n(3, "heading", "7:00 AM", 3, [4], parent=2), n(4, "StaticText", "7:00 AM", 4, [], parent=3),
             n(5, "StaticText", "4 spots", 5, [], parent=2)]
    assert lines(page.format_snapshot(nodes, URL, TITLE))[1:] == [
        '- link "View details" [e2]', '  - heading "7:00 AM" [e3]', '  - StaticText "4 spots" [e5]']


def test_a_glyph_is_left_out_only_inside_a_control():
    nodes = [n(1, "RootWebArea", "T", 1, [2, 4, 6]), n(2, "button", "Cart", 2, [3], parent=1),
             n(3, "StaticText", "3", 3, [], parent=2), n(4, "button", "Next page", 4, [5], parent=1),
             n(5, "StaticText", "›", 5, [], parent=4), n(6, "StaticText", "·", 6, [], parent=1)]
    assert lines(page.format_snapshot(nodes, URL, TITLE))[1:] == [
        '- button "Cart" [e2]', '  - StaticText "3" [e3]', '- button "Next page" [e4]', '- StaticText "·" [e6]']


# ax_dates.json: Accessibility.getFullAXTree of stealth-check/www/dates.html, captured from real Chrome 158 (headless,
# throwaway profile; evidence/issues/178-snapshot-control-states/rf1-coder/capture-dates.txt).
def test_a_date_or_time_fields_parts_list_their_value_once():
    """Chrome draws each part's value as text under the part: "01" for a month of 1, "January", the "mm" of an empty
    field. The part's line already holds its value, so that text gets no line of its own."""
    import json
    from pathlib import Path
    out = page.format_snapshot(json.loads((Path(__file__).parent / "ax_dates.json").read_text()), URL, "dates")
    drawn = ["01", "02", "mm", "dd", "yyyy", "07", "05", "January"]
    assert not [ln for ln in lines(out) if any(f'StaticText "{t}"' in ln for t in drawn)], out
    assert '- spinbutton "Month Month" = "1" [e' in out and '- spinbutton "Hours Hours" = "7" [e' in out, out


# ax_editors.json: Accessibility.getFullAXTree of stealth-check/www/fields.html with the #286 editors, and of its
# editor iframe, captured from real Chrome 158 (headless, throwaway profile;
# evidence/issues/286-contenteditable-textbox/r1-coder/capture.py).
def test_an_editor_with_no_aria_role_is_a_textbox():
    """#286: Chrome gives an editing host with no ARIA role the role `generic`: a bare contenteditable div, Quill's
    empty editor, the body of a TinyMCE or CKEditor 4 iframe. Each is a textbox, with what it holds as the value, and
    the text it holds gets no line of its own."""
    import json
    from pathlib import Path
    cap = json.loads((Path(__file__).parent / "ax_editors.json").read_text())
    frame = cap["frames"][0]
    body = lines(page.format_snapshot(cap["page"], URL, "fields", frames={(0, frame["owner"]): (1, frame["nodes"])}))
    assert '- textbox "" = "has text" [e109]' in body
    assert '- textbox "" [e138]' in body
    i = body.index('- iframe "Rich Text Area" -> about:srcdoc')
    assert body[i + 1] == '  - textbox "Rich Text Area" [f1e141]'
    assert not [ln for ln in body if 'StaticText "has text"' in ln]


def test_only_the_editing_host_is_a_textbox():
    """#286, shapes Chrome 158 gives (evidence/issues/286-contenteditable-textbox/r1-coder/ax_shapes.json): a
    `<p contenteditable>` is a textbox too. What is inside an editor is editable but not focusable, so it is never a
    textbox of its own. A designMode document's root is editable and focusable as well, but its body is the editor."""
    editable, focusable = prop("editable", "token", "richtext"), prop("focusable", "booleanOrUndefined", True)
    root = n(1, "RootWebArea", "T", 1, [4])
    root["properties"] = [focusable]
    para = n(4, "paragraph", "", 4, [5], parent=1)
    para["value"] = {"type": "string", "value": "para editable"}
    para["properties"] = [focusable, editable]
    text = n(5, "StaticText", "para editable", 5, parent=4)
    text["properties"] = [editable]
    assert lines(page.format_snapshot([root, para, text], URL, TITLE))[1:] == ['- textbox "" = "para editable" [e4]']

    doc = n(3, "RootWebArea", "", 3, [21])
    doc["properties"] = [focusable, editable]
    host = n(21, "generic", "", 21, [12], parent=3)
    host["properties"] = [focusable, editable]
    block = n(12, "paragraph", "", 12, [13], parent=21)
    block["properties"] = [editable]
    line = n(13, "StaticText", "design mode text", 13, parent=12)
    line["properties"] = [editable]
    assert lines(page.format_snapshot([doc, host, block, line], URL, TITLE))[1:] == [
        '- textbox "" [e21]', '  - StaticText "design mode text" [e13]']


EDITABLE, FOCUSABLE = prop("editable", "token", "richtext"), prop("focusable", "booleanOrUndefined", True)


def with_props(node, *props, value=None):
    node["properties"] = list(props)
    if value is not None:
        node["value"] = {"type": "string", "value": value}
    return node


def test_an_editor_holding_more_than_its_line_shows_keeps_its_text_lines():
    """#286 V1: an editor's line cuts its value at 100 chars, so the text inside it keeps its own lines and `--find`
    still reaches a word past the cut. Chrome 158's shape for a contenteditable div holding two paragraphs
    (evidence/issues/286-contenteditable-textbox/rf1-coder/caps/ax_long.html.json)."""
    first = ("Paragraph one is long enough that, together with the next one, it passes the hundred character cut of a "
             "value.")
    last = "The bare div ends with the word zebra."
    nodes = [n(1, "RootWebArea", TITLE, 1, [19]),
             with_props(n(19, "generic", "", 19, [14, 16], parent=1), FOCUSABLE, EDITABLE, value=f"{first}\n\n{last}"),
             with_props(n(14, "paragraph", "", 14, [15], parent=19), EDITABLE),
             with_props(n(15, "StaticText", first, 15, parent=14), EDITABLE),
             with_props(n(16, "paragraph", "", 16, [17], parent=19), EDITABLE),
             with_props(n(17, "StaticText", last, 17, parent=16), EDITABLE)]
    assert lines(page.format_snapshot(nodes, URL, TITLE))[1:] == [
        '- textbox "" = "Paragraph one is long enough that, together with the next one, it passes the hundred character '
        'cut o…" [e19]',
        f'  - StaticText "{first}" [e15]',
        f'  - StaticText "{last}" [e17]']
    assert f'StaticText "{last}" [e17]' in page.format_snapshot(nodes, URL, TITLE, find="zebra")


def test_a_focusable_element_inside_an_editor_is_part_of_it():
    """#286 V2: Chrome 158 marks a focusable element inside an editor (a tabindex child, also one under a wrapper it
    ignores) editable and focusable, like the editor itself. It belongs to the editor's one textbox line, also when the
    page gave the editor role=textbox, and its text is not listed again. An editor inside a heading is still a textbox
    of its own (evidence/issues/286-contenteditable-textbox/rf1-coder/caps/ax_nested.html.json)."""
    nodes = [n(1, "RootWebArea", TITLE, 1, [31, 32, 29, 27]),
             with_props(n(31, "generic", "", 31, [48], parent=1), FOCUSABLE, EDITABLE, value="tab child"),
             with_props(n(48, "generic", "", 48, [3], parent=31), FOCUSABLE, EDITABLE),
             with_props(n(3, "StaticText", "tab child", 3, parent=48), EDITABLE),
             with_props(n(32, "generic", "", 32, [49], parent=1), FOCUSABLE, EDITABLE, value="deep tab"),
             n(49, "none", "", 49, [50], ignored=True, parent=32),
             with_props(n(50, "generic", "", 50, [4], parent=49), FOCUSABLE, EDITABLE),
             with_props(n(4, "StaticText", "deep tab", 4, parent=50), EDITABLE),
             with_props(n(29, "textbox", "Role box", 29, [67], parent=1), FOCUSABLE, EDITABLE, value="tab in role box"),
             with_props(n(67, "generic", "", 67, [30], parent=29), FOCUSABLE, EDITABLE),
             with_props(n(30, "StaticText", "tab in role box", 30, parent=67), EDITABLE),
             n(27, "heading", "editable title", 27, [45], parent=1),
             with_props(n(45, "generic", "", 45, [28], parent=27), FOCUSABLE, EDITABLE, value="editable title"),
             with_props(n(28, "StaticText", "editable title", 28, parent=45), EDITABLE)]
    assert lines(page.format_snapshot(nodes, URL, TITLE))[1:] == [
        '- textbox "" = "tab child" [e31]',
        '- textbox "" = "deep tab" [e32]',
        '- textbox "Role box" = "tab in role box" [e29]',
        '- heading "editable title" [e27]',
        '  - textbox "" = "editable title" [e45]']


def test_find_reads_a_value():
    """#286: a short editor's text is its line's value, with no text line under it, so `--find` reads values too, as
    main found that text in its own line. A filled field is found by its value the same way."""
    city = n(2, "textbox", "City", 2, parent=1)
    city["value"] = {"type": "string", "value": "San Jose"}
    nodes = [n(1, "RootWebArea", TITLE, 1, [19, 2, 3]),
             with_props(n(19, "generic", "", 19, [18], parent=1), FOCUSABLE, EDITABLE, value="has text"),
             with_props(n(18, "StaticText", "has text", 18, parent=19), EDITABLE),
             city, n(3, "button", "Go", 3, parent=1)]
    assert lines(page.format_snapshot(nodes, URL, TITLE, find="HAS TEXT"))[1:] == ['- textbox "" = "has text" [e19]']
    assert lines(page.format_snapshot(nodes, URL, TITLE, find="san jose"))[1:] == ['- textbox "City" = "San Jose" [e2]']


def test_a_long_field_with_a_role_of_its_own_lists_only_its_cut_value():
    """#286 R2V1: a textarea or a role=textbox editor holding more than its line shows lists only its cut value, as
    main did, so a long one cannot fill the snapshot and push out the form's buttons. Only an editor the snapshot
    calls a textbox itself keeps its text lines. Chrome 158's shapes
    (evidence/issues/286-contenteditable-textbox/rf1-coder/caps/ax_long.html.json)."""
    notes = ("Paragraph one is long enough that, together with the next one, it passes the hundred character cut of a "
             "value. The textarea ends with the word walrus.")
    reply = notes.replace("textarea", "role box")
    nodes = [n(1, "RootWebArea", TITLE, 1, [2, 12, 30]),
             with_props(n(2, "textbox", "Notes", 2, [23], parent=1), FOCUSABLE, prop("editable", "token", "plaintext"),
                        value=notes),
             with_props(n(23, "generic", "", 23, [7], parent=2), prop("editable", "token", "plaintext")),
             with_props(n(7, "StaticText", notes, 7, parent=23), prop("editable", "token", "plaintext")),
             with_props(n(12, "textbox", "Role box", 12, [13], parent=1), FOCUSABLE, EDITABLE, value=reply),
             with_props(n(13, "StaticText", reply, 13, parent=12), EDITABLE),
             n(30, "button", "Send", 30, parent=1)]
    cut = "Paragraph one is long enough that, together with the next one, it passes the hundred character cut o…"
    assert lines(page.format_snapshot(nodes, URL, TITLE))[1:] == [
        f'- textbox "Notes" = "{cut}" [e2]', f'- textbox "Role box" = "{cut}" [e12]', '- button "Send" [e30]']


# ---- issue #353: which way a table column is sorted ---------------------------------------------------------------
# ax_table.json: Accessibility.getFullAXTree of stealth-check/www/table.html after two clicks on its Points button (the
# rows sorted by Points, descending), captured from real Chrome 159 (headless, throwaway profile;
# evidence/issues/353-table-sort-state/r1-coder/capture.py). Chrome reports no sort state in it.
def table():
    import json
    from pathlib import Path
    return json.loads((Path(__file__).parent / "ax_table.json").read_text())


def page_sorts(nodes, points="descending"):
    """What table.html sets once sorted by Points, in Tab.sorts' shape {backend id: aria-sort}: `none` on the other
    sortable headers, nothing on Player."""
    return {backend(nodes, "columnheader", name): "none" for name in ("Team", "Games", "Goals", "Assists")} | {
        backend(nodes, "columnheader", "Points"): points}


def test_the_sorted_columns_button_line_says_which_way():
    nodes = table()
    out = page.format_snapshot(nodes, URL, "Player stats", sorts=page_sorts(nodes))
    assert line_for(out, "button", "Points") == '- button "Points" (sorted descending) [e27]'
    assert out.replace(" (sorted descending)", "") == page.format_snapshot(nodes, URL, "Player stats")
    assert sum("sorted" in ln for ln in lines(out)) == 1


def test_ascending_and_other_print_as_set():
    nodes = table()
    for value in ("ascending", "other"):
        out = page.format_snapshot(nodes, URL, "Player stats", sorts=page_sorts(nodes, value))
        assert line_for(out, "button", "Points") == f'- button "Points" (sorted {value}) [e27]'


def test_a_header_with_no_direction_prints_as_on_main():
    """`none`, no aria-sort at all, a value ARIA does not define, and aria-sort on an element that is not a column or
    row header print nothing."""
    nodes = table()
    main = page.format_snapshot(nodes, URL, "Player stats")
    points = backend(nodes, "columnheader", "Points")
    for sorts in ({}, page_sorts(nodes, "none"), {points: ""}, {points: "asc"},
                  {backend(nodes, "button", "Points"): "descending"},
                  {backend(nodes, "table", "Season scoring"): "ascending"}):
        assert page.format_snapshot(nodes, URL, "Player stats", sorts=sorts) == main, sorts


def test_with_all_the_header_line_carries_the_sort():
    nodes = table()
    out = page.format_snapshot(nodes, URL, "Player stats", all_nodes=True, sorts=page_sorts(nodes))
    assert line_for(out, "columnheader", "Points") == '- columnheader "Points" (sorted descending) [e26]'
    assert line_for(out, "button", "Points") == '- button "Points" [e27]'


def test_the_sort_comes_after_the_other_states():
    nodes = table()
    button = next(x for x in nodes if x.get("backendDOMNodeId") == backend(nodes, "button", "Points"))
    button["properties"] = button.get("properties", []) + [prop("focused", "booleanOrUndefined", True)]
    out = page.format_snapshot(nodes, URL, "Player stats", sorts=page_sorts(nodes))
    assert line_for(out, "button", "Points") == '- button "Points" (focused, sorted descending) [e27]'


def test_a_header_with_no_button_carries_the_sort_on_its_first_line_only():
    """A header the default snapshot does not list gives its sort to the first line listed inside it, and to no other
    line: a header that lists nothing inside it passes its sort on to nothing."""
    nodes = [n(1, "RootWebArea", TITLE, 1, [2]),
             n(2, "table", "", 2, [3, 10], parent=1),
             n(3, "row", "", 3, [4, 7, 8], parent=2),
             n(4, "columnheader", "Date", 4, [5, 6], parent=3),
             n(5, "StaticText", "Date", 5, parent=4),
             n(6, "button", "Sort by date", 6, parent=4),
             n(7, "columnheader", "", 7, parent=3),
             n(8, "columnheader", "Team", 8, [9], parent=3),
             n(9, "StaticText", "Team", 9, parent=8),
             n(10, "row", "", 10, [11], parent=2),
             n(11, "rowheader", "Price", 11, [12], parent=10),
             n(12, "StaticText", "Price", 12, parent=11)]
    out = page.format_snapshot(nodes, URL, TITLE, sorts={4: "ascending", 7: "descending", 11: "other"})
    assert lines(out)[1:] == ['- StaticText "Date" (sorted ascending) [e5]', '- button "Sort by date" [e6]',
                              '- StaticText "Team" [e9]', '- StaticText "Price" (sorted other) [e12]']


def test_tab_reads_aria_sort_with_one_isolated_world_call_and_one_describe():
    """The read is one script run in the abx world, which returns the node holding every element with aria-sort, then
    one DOM.describeNode of that node, whole and through shadow roots."""
    import asyncio
    th = lambda b, *attrs, **more: {"backendNodeId": b, "nodeType": 1, "nodeName": "TH", "attributes": list(attrs),
                                    **more}
    row = {"backendNodeId": 11, "nodeType": 1, "nodeName": "TR", "attributes": [], "children": [
        th(20, "scope", "col", "aria-sort", "none", children=[th(21, "type", "button")]),
        th(26, "aria-sort", "descending"),
        th(30, "class", "x-head", shadowRoots=[{"backendNodeId": 31, "nodeType": 11, "nodeName": "#document-fragment",
                                                 "children": [th(32, "role", "columnheader", "aria-sort", "ascending")]}])]}
    sent = []

    class FakeCDP:
        def __init__(self, found):
            self.found = found

        async def send(self, method, params=None, session_id=None, **kw):
            sent.append(method)
            if method == "Page.createIsolatedWorld":
                assert params["worldName"] == "abx"
                return {"executionContextId": 9}
            if method == "Runtime.evaluate":
                assert params["contextId"] == 9
                return {"result": {"type": "object", "subtype": "node", "objectId": "row"} if self.found
                        else {"type": "undefined"}}
            assert method == "DOM.describeNode" and params["objectId"] == "row", (method, params)
            whole = params.get("depth") == -1 and params.get("pierce")
            return {"node": row if whole else {**row, "children": []}}

    assert asyncio.run(page.Tab(FakeCDP(True), "T", "S").sorts()) == {20: "none", 26: "descending", 32: "ascending"}
    assert sent == ["Page.createIsolatedWorld", "Runtime.evaluate", "DOM.describeNode"]
    sent.clear()
    assert asyncio.run(page.Tab(FakeCDP(False), "T", "S").sorts()) == {}
    assert sent == ["Page.createIsolatedWorld", "Runtime.evaluate"], "no element with aria-sort: nothing to describe"


def test_cli_snapshot_reads_sorts_once_and_only_when_the_page_has_a_header(tmp_path):
    import asyncio
    from abx import cli

    asked = []

    class FakeTab:
        target_id = "T1"

        def __init__(self, nodes):
            self.nodes = nodes

        async def send(self, method, params=None, **kw):
            assert method == "Accessibility.getFullAXTree"
            return {"nodes": self.nodes}

        async def sorts(self):
            asked.append(self.nodes)
            return page_sorts(self.nodes)

        async def rows(self):
            return {}

        async def location(self):
            return URL, "Player stats"

        async def challenge(self):
            return None

        async def read(self, expr, default, wait=5.0):
            assert expr == cli.DOC_JS, expr
            return [1.0, 200]

        async def frame_owners(self):
            return {}

    def snapshot(nodes):
        run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path)})
        run.tab = FakeTab(nodes)
        asyncio.run(run.cmd_snapshot())
        return "\n".join(run.lines)

    nodes = table()
    assert line_for(snapshot(nodes), "button", "Points") == '- button "Points" (sorted descending) [e27]'
    assert len(asked) == 1
    asked.clear()
    assert snapshot(fixture()) == page.format_snapshot(fixture(), URL, "Player stats")
    assert asked == [], "a page with no column or row header makes no extra call"


# ---- issue #354: which rows of a long grid are drawn ----------------------------------------------------------------
# ax_grid.json: Accessibility.getFullAXTree of stealth-check/www/table.html on load, captured from real Chrome 159
# (headless, throwaway profile; evidence/issues/354-grid-row-range/r1-coder/capture.py). Its Players grid sets
# aria-rowcount=500 and has drawn its header row and player rows 2 to 30, each with aria-rowindex. Chrome reports
# neither attribute in the tree.
def grid():
    import json
    from pathlib import Path
    return json.loads((Path(__file__).parent / "ax_grid.json").read_text())


def drawn(*spans, count="500"):
    """What Tab.rows reads for a grid: (its aria-rowcount, the aria-rowindex values in it), each span a (first, last)
    run of rows drawn."""
    return count, [str(i) for first, last in spans for i in range(first, last + 1)]


def test_a_grid_with_a_row_count_gets_a_line_with_the_rows_drawn():
    """The default snapshot lists no grid. One whose aria-rowcount is read gets its line, its contents one level under
    it, and nothing else changes."""
    from itertools import takewhile
    nodes = grid()
    players = backend(nodes, "grid", "Players")
    out = lines(page.format_snapshot(nodes, URL, "Player stats", rows={players: drawn((1, 30))}))
    at = out.index(f'- grid "Players" (rows 1-30 of 500) [e{players}]')
    inside = list(takewhile(lambda ln: ln.startswith("  "), out[at + 1:]))
    assert inside[0] == '  - StaticText "Rank" [e169]' and inside[-1] == '  - gridcell "Pilots" [e396]'
    assert out[at + 1 + len(inside)] == '- StaticText "Drawn: rows 2-30" [e260]'
    assert out[:at] + [ln[2:] for ln in inside] + out[at + 1 + len(inside):] == lines(
        page.format_snapshot(nodes, URL, "Player stats"))


def test_rows_drawn_apart_print_as_runs():
    """A grid's header row stays drawn while it scrolls, and a cell or a pinned column repeats its row's index."""
    nodes = grid()
    players = backend(nodes, "grid", "Players")
    for read, text in ((drawn((1, 1), (64, 92)), "rows 1, 64-92 of 500"),
                       (drawn((1, 1), (3, 3), (5, 9)), "rows 1, 3, 5-9 of 500"),
                       (("500", ["64", "1", "65", "64", "65", "1"]), "rows 1, 64-65 of 500")):
        out = page.format_snapshot(nodes, URL, "Player stats", rows={players: read})
        assert line_for(out, "grid", "Players") == f'- grid "Players" ({text}) [e{players}]', read


def test_an_unknown_total_and_rows_with_no_index():
    """aria-rowcount=-1 says the page does not know the total. Rows with no aria-rowindex leave only the total; an index
    that is no number counts for nothing."""
    nodes = grid()
    players = backend(nodes, "grid", "Players")
    for read, text in ((drawn((1, 30), count="-1"), "rows 1-30 of unknown"), (("500", []), "500 rows"),
                       (("500", ["1", "two", "", "3"]), "rows 1, 3 of 500")):
        out = page.format_snapshot(nodes, URL, "Player stats", rows={players: read})
        assert line_for(out, "grid", "Players") == f'- grid "Players" ({text}) [e{players}]', read


def test_a_grid_or_table_without_a_row_count_prints_as_on_main():
    """No aria-rowcount, one that is no number or below -1, -1 with no row index, and aria-rowcount on an element that
    is no grid, treegrid or table print nothing."""
    nodes = grid()
    main = page.format_snapshot(nodes, URL, "Player stats")
    players = backend(nodes, "grid", "Players")
    for rows in ({}, {players: drawn((1, 30), count="")}, {players: drawn((1, 30), count="many")},
                 {players: drawn((1, 30), count="-2")}, {players: ("-1", [])},
                 {backend(nodes, "gridcell", "Ada Archer"): drawn((1, 30))},
                 {backend(nodes, "heading", "Roster"): drawn((1, 30))}):
        assert page.format_snapshot(nodes, URL, "Player stats", rows=rows) == main, rows


def test_a_table_and_a_treegrid_take_the_range_too():
    nodes = grid()
    season = backend(nodes, "table", "Season scoring")
    out = page.format_snapshot(nodes, URL, "Player stats", rows={season: drawn((1, 11), count="121")})
    assert line_for(out, "table", "Season scoring") == f'- table "Season scoring" (rows 1-11 of 121) [e{season}]'
    tree = [n(1, "RootWebArea", TITLE, 1, [2]),
            n(2, "treegrid", "Files", 2, [3], parent=1),
            n(3, "row", "", 3, [4], parent=2),
            n(4, "gridcell", "notes.txt", 4, parent=3)]
    assert lines(page.format_snapshot(tree, URL, TITLE, rows={2: drawn((7, 7), count="40")}))[1:] == [
        '- treegrid "Files" (rows 7 of 40) [e2]', '  - gridcell "notes.txt" [e4]']


def test_with_all_the_grid_line_adds_the_range():
    nodes = grid()
    players = backend(nodes, "grid", "Players")
    out = page.format_snapshot(nodes, URL, "Player stats", all_nodes=True, rows={players: drawn((1, 30))})
    assert line_for(out, "grid", "Players") == f'- grid "Players" (rows 1-30 of 500) [e{players}]'
    assert out.replace(" (rows 1-30 of 500)", "") == page.format_snapshot(nodes, URL, "Player stats", all_nodes=True)


def test_the_range_comes_after_the_grids_states():
    nodes = grid()
    players = backend(nodes, "grid", "Players")
    node = next(x for x in nodes if x.get("backendDOMNodeId") == players)
    node["properties"] = node.get("properties", []) + [prop("focused", "booleanOrUndefined", True)]
    out = page.format_snapshot(nodes, URL, "Player stats", rows={players: drawn((1, 30))})
    assert line_for(out, "grid", "Players") == f'- grid "Players" (focused, rows 1-30 of 500) [e{players}]'


def test_a_grid_inside_an_iframe_prints_as_on_main():
    """Only the page's own grids are read; a frame's node may carry the same backend id as one of them."""
    page_nodes = [n(1, "RootWebArea", TITLE, 1, [2, 4]),
                  n(2, "grid", "Players", 2, [3], parent=1),
                  n(3, "gridcell", "Ada", 3, parent=2),
                  n(4, "Iframe", "Embedded", 4, parent=1)]
    sub = [n(1, "RootWebArea", "Frame", 1, [2]),
           n(2, "grid", "Players", 2, [3], parent=1),
           n(3, "gridcell", "Ben", 3, parent=2)]
    sub[0]["properties"] = [prop("url", "string", "https://example.com/frame")]
    out = page.format_snapshot(page_nodes, URL, TITLE, frames={(0, 4): (1, sub)}, rows={2: drawn((1, 1))})
    assert lines(out)[1:] == ['- grid "Players" (rows 1 of 500) [e2]', '  - gridcell "Ada" [e3]',
                              '- iframe "Embedded" -> https://example.com/frame', '  - gridcell "Ben" [f1e3]']


def test_tab_reads_row_counts_with_one_isolated_world_call_and_one_describe():
    """The read is one script run in the abx world, which returns the node holding every element with aria-rowcount,
    then one DOM.describeNode of that node, whole and through shadow roots. Each such element gets the aria-rowindex
    values in it, in order."""
    import asyncio
    div = lambda b, *attrs, **more: {"backendNodeId": b, "nodeType": 1, "nodeName": "DIV", "attributes": list(attrs),
                                     **more}
    holder = div(10, "class", "page", children=[
        div(11, "role", "grid", "aria-rowcount", "500", children=[
            div(12, "role", "row", "aria-rowindex", "1", children=[div(13, "role", "columnheader")]),
            div(14, "role", "row", "aria-rowindex", "64", children=[div(15, "role", "gridcell", "aria-rowindex", "64")]),
            div(16, "role", "row", "aria-rowindex", "65")]),
        div(20, "class", "host", shadowRoots=[{"backendNodeId": 21, "nodeType": 11, "nodeName": "#document-fragment",
                                               "children": [div(22, "role", "treegrid", "aria-rowcount", "-1",
                                                                children=[div(23, "aria-rowindex", "7")])]}]),
        div(30, "role", "row", "aria-rowindex", "3")])
    sent = []

    class FakeCDP:
        def __init__(self, found):
            self.found = found

        async def send(self, method, params=None, session_id=None, **kw):
            sent.append(method)
            if method == "Page.createIsolatedWorld":
                assert params["worldName"] == "abx"
                return {"executionContextId": 9}
            if method == "Runtime.evaluate":
                assert params["contextId"] == 9
                return {"result": {"type": "object", "subtype": "node", "objectId": "holder"} if self.found
                        else {"type": "undefined"}}
            assert method == "DOM.describeNode" and params["objectId"] == "holder", (method, params)
            whole = params.get("depth") == -1 and params.get("pierce")
            return {"node": holder if whole else {**holder, "children": []}}

    assert asyncio.run(page.Tab(FakeCDP(True), "T", "S").rows()) == {11: ("500", ["1", "64", "64", "65"]),
                                                                     22: ("-1", ["7"])}
    assert sent == ["Page.createIsolatedWorld", "Runtime.evaluate", "DOM.describeNode"]
    sent.clear()
    assert asyncio.run(page.Tab(FakeCDP(False), "T", "S").rows()) == {}
    assert sent == ["Page.createIsolatedWorld", "Runtime.evaluate"], "no element with aria-rowcount: nothing to describe"


def test_a_grid_in_a_cell_of_another_grid_keeps_its_row_indexes_to_itself():
    """A master/detail grid draws, in a cell of its row 3, a detail grid that sets its own aria-rowcount. The detail
    grid's aria-rowindex values number its own rows: the outer grid reads only rows 1 to 5."""
    import asyncio
    div = lambda b, *attrs, children=(): {"backendNodeId": b, "nodeType": 1, "nodeName": "DIV",
                                          "attributes": list(attrs), "children": list(children)}
    row = lambda b, i, *children: div(b, "role", "row", "aria-rowindex", i, children=children)
    orders = div(11, "role", "grid", "aria-rowcount", "100", children=[
        row(12, "1"), row(13, "2"),
        row(14, "3", div(15, "role", "gridcell", children=[div(16, "role", "grid", "aria-rowcount", "1000", children=[
            row(17, "900"), row(18, "901"), row(19, "902")])])),
        row(20, "4"), row(21, "5")])

    class FakeCDP:
        async def send(self, method, params=None, session_id=None, **kw):
            return {"Page.createIsolatedWorld": {"executionContextId": 9},
                    "Runtime.evaluate": {"result": {"type": "object", "subtype": "node", "objectId": "orders"}},
                    "DOM.describeNode": {"node": orders}}[method]

    assert asyncio.run(page.Tab(FakeCDP(), "T", "S").rows()) == {11: ("100", ["1", "2", "3", "4", "5"]),
                                                                 16: ("1000", ["900", "901", "902"])}


def test_cli_snapshot_reads_rows_once_and_only_when_the_page_has_a_grid_or_table(tmp_path):
    import asyncio
    from abx import cli

    asked = []

    class FakeTab:
        target_id = "T1"

        def __init__(self, nodes):
            self.nodes = nodes

        async def send(self, method, params=None, **kw):
            assert method == "Accessibility.getFullAXTree"
            return {"nodes": self.nodes}

        async def sorts(self):
            return {}

        async def rows(self):
            asked.append(self.nodes)
            return {x["backendDOMNodeId"]: drawn((1, 30)) for x in self.nodes
                    if x.get("role", {}).get("value") in ("grid", "treegrid") and not x.get("ignored")}

        async def location(self):
            return URL, "Player stats"

        async def challenge(self):
            return None

        async def read(self, expr, default, wait=5.0):
            assert expr == cli.DOC_JS, expr
            return [1.0, 200]

        async def frame_owners(self):
            return {}

    def snapshot(nodes):
        run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path)})
        run.tab = FakeTab(nodes)
        asyncio.run(run.cmd_snapshot())
        return "\n".join(run.lines)

    nodes = grid()
    players = backend(nodes, "grid", "Players")
    assert line_for(snapshot(nodes), "grid", "Players") == f'- grid "Players" (rows 1-30 of 500) [e{players}]'
    assert len(asked) == 1
    asked.clear()
    tree = [n(1, "RootWebArea", TITLE, 1, [2]), n(2, "treegrid", "Files", 2, [3], parent=1),
            n(3, "gridcell", "notes.txt", 3, parent=2)]
    assert lines(snapshot(tree))[1] == '- treegrid "Files" (rows 1-30 of 500) [e2]'
    assert len(asked) == 1
    asked.clear()
    assert snapshot(fixture()) == page.format_snapshot(fixture(), URL, "Player stats")
    assert asked == [], "a page with no grid, treegrid or table makes no extra call"
