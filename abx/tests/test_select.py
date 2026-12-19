"""`abx select <ref> "<option>"` (#6): pick an option of a native <select> the way a keyboard user does.

Spike (screen locked, Chrome on macOS, evidence/issues/6-native-select/r1-coder/spike.txt): a click on the select
focuses it and opens its menu (AX `expanded: true`); CDP Escape/Enter/ArrowDown do not close or move it, but typed
letters do select by type-ahead, firing trusted `input` + `change`; a second click on the select closes the menu.
So: click, type the option's label until it is selected, click again if the menu is open. Never set the value from
script (a `change` with no key behind it is a tell)."""
import asyncio
import random
import re
from pathlib import Path

import pytest

from abx import cli, page

URL = "http://127.0.0.1:8771/select.html"
COUNTRIES = ["Choose…", "Canada", "France", "United Kingdom", "United States", "Uruguay"]


# ---- option matching (pure) ----------------------------------------------------------------------------------------
def opts(*labels, disabled=()):
    return [[label, label in disabled] for label in labels]


def test_pick_option_exact_then_case_and_whitespace_insensitive():
    o = opts(*COUNTRIES)
    assert page.pick_option(o, "France") == 2
    assert page.pick_option(o, "united  states ") == 4
    assert page.pick_option(opts("a", "A"), "A") == 1, "an exact match wins over a case-insensitive one"


def test_pick_option_unknown_lists_the_options():
    with pytest.raises(ValueError) as e:
        page.pick_option(opts(*COUNTRIES), "Germany")
    assert "Germany" in str(e.value) and "Canada" in str(e.value) and "Uruguay" in str(e.value)


def test_pick_option_disabled_refused():
    with pytest.raises(ValueError, match="disabled"):
        page.pick_option(opts("Small", "Medium", disabled=("Medium",)), "Medium")


# ---- CLI parsing ---------------------------------------------------------------------------------------------------
def test_parser_select():
    a = cli.parser().parse_args(["select", "e4", "United States"])
    assert (a.command, a.ref, a.option) == ("select", 4, "United States")


@pytest.mark.parametrize("argv", [["select", "300,200", "France"], ["select", "e4"]])
def test_parser_select_usage_errors(argv):
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(argv)
    assert e.value.code == 2


# ---- the select flow against a fake tab ------------------------------------------------------------------------------
class FakeTab(page.Tab):
    """A <select> whose type-ahead picks the first option whose label starts with what was typed (case-insensitive).
    Records every CDP call and click; a click toggles the menu when `opens` (macOS)."""

    def __init__(self, labels, selected=0, opens=True, disabled=()):
        super().__init__(None, "T", "S")
        self.labels, self.sel, self.opens, self.disabled = labels, selected, opens, disabled
        self.open, self.typed, self.log = False, "", []

    async def send(self, method, params=None, **kw):
        self.log.append((method, params))
        assert method == "Input.dispatchKeyEvent", method
        if params.get("text"):
            self.typed += params["text"]
            hit = next((i for i, l in enumerate(self.labels) if l.lower().startswith(self.typed.lower())), None)
            if hit is not None:
                self.sel = hit

    async def call(self, backend_id, fn, *args):
        self.log.append(("call", fn))
        if fn == page.SELECT_JS:
            return {"options": opts(*self.labels, disabled=self.disabled), "selected": self.sel}
        assert fn == page.SELECTED_JS, fn
        return self.sel

    async def click_node(self, backend_id):
        self.log.append(("click", backend_id))
        self.open = self.opens and not self.open

    async def expanded(self, backend_id):
        return self.open

    async def location(self):
        return URL, "Select page"

    async def eval(self, expr):
        assert expr == cli.DOC_JS, expr
        return [1.0, 200]


class ChromeTab(FakeTab):
    """Blink's type-ahead (third_party/blink/renderer/core/html/forms/type_ahead.cc), on a clock advanced by sleeps:
    keys less than 1 s apart build a prefix matched from the selected option on, but a lone character, or the same
    character again, jumps to the next option after the selected one that starts with it (wrapping)."""

    def __init__(self, labels, selected=0):
        super().__init__(labels, selected)
        self.clock, self.last, self.repeating = 0.0, -10.0, None

    async def send(self, method, params=None, **kw):
        self.log.append((method, params))
        c = params.get("text")
        if not c:
            return
        if self.clock - self.last > 1:
            self.typed = ""
        self.last, self.typed = self.clock, self.typed + c
        if c == self.repeating or len(self.typed) == 1:
            prefix, start, self.repeating = c, self.sel + 1, c
        else:
            prefix, start, self.repeating = self.typed, self.sel, None
        n = len(self.labels)
        self.sel = next((i % n for i in range(start, start + n) if self.labels[i % n].lower().startswith(prefix.lower())),
                        self.sel)

    async def sleep(self, s):
        self.clock += s


def run_select(monkeypatch, tab, option):
    async def act(self, kind, fn, domain=None):
        await fn()

    async def settle(self, *a, **k):
        pass

    async def no_sleep(s):
        pass

    monkeypatch.setattr(cli.Run, "act", act)
    monkeypatch.setattr(cli.Run, "settle", settle)
    monkeypatch.setattr(page.asyncio, "sleep", tab.sleep if isinstance(tab, ChromeTab) else no_sleep)
    run = cli.Run(cli.parser().parse_args(["select", "e4", option]), {"ABX_HOME": "/nonexistent"})
    run.tab, run.state = tab, {"snapshot": {"targetId": "T", "url": URL, "doc": 1.0}}
    try:
        asyncio.run(run.cmd_select())
        return run.lines, None
    except cli.Fail as e:
        return run.lines, e


def clicks(tab):
    return [e for e in tab.log if e[0] == "click"]


def key_downs(tab):
    return [p for m, p in tab.log if m == "Input.dispatchKeyEvent" and p.get("text")]


def test_select_types_only_until_selected_then_closes_menu(monkeypatch):
    tab = FakeTab(COUNTRIES)
    lines, err = run_select(monkeypatch, tab, "France")
    assert err is None and 'selected: "France"' in lines
    assert tab.sel == 2 and tab.typed == "F", "type-ahead: stop as soon as the option is selected"
    assert len(clicks(tab)) == 2 and not tab.open, "click to focus (opens the macOS menu), click again to close it"
    assert tab.log.index(clicks(tab)[0]) < tab.log.index(next(e for e in tab.log if e[0] == "Input.dispatchKeyEvent"))


def test_select_multi_char_type_ahead(monkeypatch):
    tab = FakeTab(COUNTRIES)
    lines, err = run_select(monkeypatch, tab, "United States")
    assert err is None and tab.sel == 4 and tab.typed == "United S"
    assert [k["key"] for k in key_downs(tab)] == list("United S")
    assert not tab.open


def test_select_no_second_click_when_menu_did_not_open(monkeypatch):
    tab = FakeTab(COUNTRIES, opens=False)
    lines, err = run_select(monkeypatch, tab, "Canada")
    assert err is None and tab.sel == 1 and len(clicks(tab)) == 1


def test_select_already_selected_touches_nothing(monkeypatch):
    tab = FakeTab(COUNTRIES, selected=2)
    lines, err = run_select(monkeypatch, tab, "france")
    assert err is None and 'selected: "France"' in lines
    assert clicks(tab) == [] and key_downs(tab) == []


def test_select_unknown_option_fails_before_any_input(monkeypatch):
    tab = FakeTab(COUNTRIES)
    lines, err = run_select(monkeypatch, tab, "Germany")
    assert err is not None and err.code == 1 and "Germany" in str(err) and "Canada" in str(err)
    assert clicks(tab) == [] and key_downs(tab) == []


@pytest.mark.parametrize("options,selected,option", [(["Choose", "\u00c5land", "Austria"], 0, "\u00c5land"),
                                                     (["", "Small", "Large"], 1, "")])
def test_select_untypeable_label_fails_before_any_input(monkeypatch, options, selected, option):
    tab = FakeTab(options, selected=selected)  # no US-keyboard prefix to type: refuse like an unknown option
    lines, err = run_select(monkeypatch, tab, option)
    assert err is not None and err.code == 1
    assert clicks(tab) == [] and key_downs(tab) == []


def test_select_unreachable_by_typing_fails_and_closes_menu(monkeypatch):
    tab = FakeTab(["Zug", "Zürich"])  # only "Z" is typeable on a US keyboard, and it selects Zug
    lines, err = run_select(monkeypatch, tab, "Zürich")
    assert err is not None and err.code == 1 and "Zürich" in str(err)
    assert set(tab.typed) == {"Z"} and len(tab.typed) <= 3, "only the US-keyboard part, once more per option with it"
    assert not tab.open and len(clicks(tab)) == 2


def test_select_shared_ascii_prefix_reached_on_chrome_type_ahead(monkeypatch):
    tab = ChromeTab(["City", "Zug", "Zürich"])  # "Z" selects Zug; once the type-ahead forgets, "Z" again selects Zürich
    lines, err = run_select(monkeypatch, tab, "Zürich")
    assert err is None and tab.sel == 2 and [k["key"] for k in key_downs(tab)] == ["Z", "Z"]


DAYS = ["Day"] + [str(d) for d in range(1, 32)]


@pytest.mark.parametrize("selected, want", [(0, "11"), (0, "22"), (0, "2"), (0, "12"), (0, "31"), (10, "2"), (10, "11"),
                                            (31, "2"), (2, "1")])
def test_select_repeated_or_lone_character_options_on_chrome_type_ahead(monkeypatch, selected, want):
    """Typing "11" selects 1 then 10 (a repeated character cycles), and "2" with 10 selected selects 20 (a lone
    character searches after the selected option): after the type-ahead forgets (1 s), pressing the first character
    again walks the options starting with it until the wanted one is selected, at most once per such option."""
    tab = ChromeTab(DAYS, selected)
    lines, err = run_select(monkeypatch, tab, want)
    assert err is None and DAYS[tab.sel] == want and f'selected: "{want}"' in lines
    starting = sum(d.startswith(want[0]) for d in DAYS)
    assert len(key_downs(tab)) <= len(want) + starting and not tab.open


def test_select_waits_for_type_ahead_to_forget_before_cycling(monkeypatch):
    tab = ChromeTab(["Pick", "Ab é", "Ab ü"])  # "Ab " selects "Ab é"; "A" right after would search for "Ab A"
    lines, err = run_select(monkeypatch, tab, "Ab ü")
    assert err is None and tab.sel == 2 and "".join(k["key"] for k in key_downs(tab)) == "Ab A"


def test_select_type_ahead_prefix_on_chrome_model(monkeypatch):
    tab = ChromeTab(COUNTRIES, selected=4)  # United States -> Canada passes "Choose…" on the way
    lines, err = run_select(monkeypatch, tab, "Canada")
    assert err is None and tab.sel == 1 and "".join(k["key"] for k in key_downs(tab)) == "Ca"


def test_select_js_counts_options_of_a_disabled_optgroup_and_hidden_ones_as_unavailable():
    """option.disabled is false for an option inside <optgroup disabled> (nobody can choose it, and type-ahead skips
    it); :disabled matches both. A hidden option is refused like other invisible targets (honeypot risk)."""
    assert "o.matches(':disabled') || o.hidden" in page.SELECT_JS


def test_select_page_changed_mid_way_is_reported_not_a_raw_cdp_error(monkeypatch):
    """A jump menu: the first option passed on the way runs onchange, which navigates; the select is then gone."""
    tab = FakeTab(COUNTRIES)

    async def call(backend_id, fn, *args):
        if fn == page.SELECT_JS:
            return {"options": opts(*COUNTRIES), "selected": 0}
        raise cli.CDPError("DOM.resolveNode: Node with given id does not belong to the document")

    async def location():
        return (URL + "?v=gb" if tab.typed else URL), "Select page"
    tab.call, tab.location = call, location
    lines, err = run_select(monkeypatch, tab, "United States")
    assert err is not None and err.code == 1 and "CDPError" not in str(err)
    assert str(err) == f"the page changed while selecting (now {URL}?v=gb); run snapshot"
    assert len(key_downs(tab)) == 1 and not tab.open, "stops at the first key, and closes the menu if still open"


def test_select_refuses_non_select(monkeypatch):
    tab = FakeTab(COUNTRIES)

    async def call(backend_id, fn, *args):
        return "not a <select>"
    tab.call = call
    lines, err = run_select(monkeypatch, tab, "France")
    assert err is not None and err.code == 1 and "not a <select>" in str(err) and clicks(tab) == []


# ---- type-ahead timing ------------------------------------------------------------------------------------------------
def test_type_until_keeps_keydown_gaps_under_type_ahead_reset(monkeypatch):
    """Chrome forgets the type-ahead prefix 1 s after the last key: with `until`, no keyDown-to-keyDown gap may reach
    it (plain typing keeps its occasional 300-900 ms pauses)."""
    clock = [0.0]

    async def fake_sleep(s):
        clock[0] += s
    monkeypatch.setattr(page.asyncio, "sleep", fake_sleep)
    gaps = []
    for seed in range(20):
        tab = FakeTab(["x" * 60])
        tab.rng = random.Random(seed)
        downs = []
        orig = tab.send

        async def send(method, params=None, **kw):
            if params.get("text"):
                downs.append(clock[0])
            return await orig(method, params, **kw)
        tab.send = send

        async def never():
            return False
        reached = asyncio.run(tab.type_text("abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz", until=never))
        assert reached is False
        gaps += [b - a for a, b in zip(downs, downs[1:])]
    assert len(gaps) > 900 and max(gaps) < 0.95, max(gaps)


def test_type_until_stops_when_true(monkeypatch):
    async def no_sleep(s):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", no_sleep)
    tab = FakeTab(COUNTRIES)

    async def until():
        return tab.sel == 3
    assert asyncio.run(tab.type_text("United Kingdom", until=until)) is True
    assert tab.typed == "U"


# ---- never set the value from script -----------------------------------------------------------------------------------
def test_no_script_value_setting():
    src = "\n".join(p.read_text() for p in (Path(page.__file__).parent).glob("*.py"))
    assert not re.search(r"\.(value|selectedIndex|selected)\s*=(?!=)", src), "select must go through keys, not script"
    assert not re.search(r"dispatchEvent|new\s+Event\(", src), "no synthetic (untrusted) events"


# ---- loop 3: a change handler that navigates or re-renders (verifier r3 V7, V8) --------------------------------------
def test_type_ahead_target_is_the_only_other_option_a_typed_key_starts():
    o = opts(*COUNTRIES)
    assert page.type_ahead_target(o, 0, "C") == 1, "Choose… is the selection before: only Canada can be selected"
    assert page.type_ahead_target(o, 1, "C") == 0
    assert page.type_ahead_target(o, 0, "U") is None, "three options start with U"
    assert page.type_ahead_target(o, 0, "Un") is None, "n matches nothing, U still three"
    assert page.type_ahead_target(opts("Pick", "  spain", "Sweden"), 0, "S") is None
    assert page.type_ahead_target(opts("Pick", "  spain", "Portugal"), 0, "s") == 1, "leading blanks, any case"


def jump_tab(labels, reads, selected=0):
    """A select whose change handler navigates: SELECTED_JS answers `reads` in turn (an exception is raised), then the
    node is gone with the old document."""
    tab = FakeTab(labels, selected)
    answers = list(reads)

    async def call(backend_id, fn, *args):
        if fn == page.SELECT_JS:
            return {"options": opts(*labels), "selected": selected}
        a = answers.pop(0) if answers else cli.CDPError("DOM.resolveNode: Node with given id does not belong to the document")
        if isinstance(a, Exception):
            raise a
        return a

    async def location():
        return (URL + "?v=next" if tab.typed else URL), "Select page"
    tab.call, tab.location = call, location
    return tab


def test_select_jump_menu_whose_wanted_option_navigates_reports_selected(monkeypatch):
    """V8: the first key can only select Canada, and its change handler navigates; that is the option chosen."""
    tab = jump_tab(COUNTRIES, [])
    lines, err = run_select(monkeypatch, tab, "Canada")
    assert err is None and NOT_READ_BACK in lines, (lines, err)
    assert [k["key"] for k in key_downs(tab)] == ["C"] and not tab.open


NOT_READ_BACK = 'not read back: the page changed after typing "C", which can select only "Canada" here; snapshot to check'


def test_select_unreadable_after_navigation_never_claims_selected(monkeypatch):
    """V12: the read after the first key fails because the page navigated, and no read ever showed a change: a keydown
    handler may have swallowed the key and navigated with nothing selected, so abx must not say `selected:`."""
    tab = jump_tab(COUNTRIES, [])
    lines, err = run_select(monkeypatch, tab, "Canada")
    assert err is None and not any(l.startswith("selected:") for l in lines), lines
    assert any(l.startswith("not read back:") and '"Canada"' in l for l in lines), lines


def test_select_navigation_after_a_seen_pass_through_change_is_not_called_success(monkeypatch):
    """V8 guard: once a key is seen to move the selection to another option (United Kingdom), a navigation after a
    later key may be that option's change handler: never claim the wanted one was chosen."""
    tab = jump_tab(["Choose…", "United Kingdom", "United States"], [1])
    lines, err = run_select(monkeypatch, tab, "United States")
    assert err is not None and err.code == 1 and str(err).startswith("the page changed while selecting (now ")
    assert not any(l.startswith("selected:") for l in lines)
    assert len(key_downs(tab)) == 2


def test_select_detached_by_a_re_render_stops_before_the_next_key(monkeypatch):
    """V7: a change handler replaced the select in place (same URL); the old node still resolves, but reading it says
    it is gone (SELECTED_JS answers null), so no further key goes to the page."""
    tab = jump_tab(COUNTRIES, [None])
    lines, err = run_select(monkeypatch, tab, "United States")
    assert err is not None and err.code == 1 and "replaced" in str(err) and "run snapshot" in str(err)
    assert len(key_downs(tab)) == 1 and not tab.open


def test_selected_js_passes_the_wanted_index_so_a_detached_select_that_reached_it_still_counts(monkeypatch):
    """V7: a re-render after the wanted option was chosen leaves the old node detached with that option selected."""
    seen = []
    tab = FakeTab(COUNTRIES)

    async def call(backend_id, fn, *args):
        if fn == page.SELECT_JS:
            return {"options": opts(*COUNTRIES), "selected": 0}
        seen.append(args)
        return 2 if tab.typed else 0
    tab.call = call
    lines, err = run_select(monkeypatch, tab, "France")
    assert err is None and seen and seen[0] == ({"value": 2},)
