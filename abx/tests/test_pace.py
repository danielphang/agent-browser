"""pace.py with a fake clock. DESIGN-abx.md v2.1 "Pacing (pace.py)"; TELLS D1."""
import json
import random
import statistics

import pytest

from abx import pace

DAY = 24 * 3600


class FakeTime:
    def __init__(self, t=1_800_000_000.0):
        self.t = t
        self.slept = []

    def clock(self):
        return self.t

    def sleep(self, s):
        assert s >= 0
        self.slept.append(s)
        self.t += s


def mk(tmp_path, ft, env=None, seed=0):
    return pace.Pacer(tmp_path / "pacing.json", clock=ft.clock, sleep=ft.sleep, rng=random.Random(seed),
                      env=env if env is not None else {})


# ---- pure helpers -----------------------------------------------------------
@pytest.mark.parametrize("url,dom", [
    ("https://www.baylandsgolflinks.com/", "baylandsgolflinks.com"),
    ("https://WWW.Example.COM:8443/a?b=c", "example.com"),
    ("https://cityofpaloalto.ezlinksgolf.com/index.html#/search", "cityofpaloalto.ezlinksgolf.com"),
    ("http://127.0.0.1:8771/index.html", "127.0.0.1"),
    ("http://localhost:3000/", "localhost"),
    ("https://wwwx.example.com/", "wwwx.example.com"),
])
def test_domain_of(url, dom):
    assert pace.domain_of(url) == dom


def test_pace_skipped():
    assert pace.pace_skipped("127.0.0.1", {}) and pace.pace_skipped("localhost", {})
    assert not pace.pace_skipped("example.com", {})
    assert not pace.pace_skipped("example.com", {"ABX_PACE": "1"})
    assert pace.pace_skipped("example.com", {"ABX_PACE": "0"})


@pytest.mark.parametrize("kind,median", [("open", 5.0), ("act", 2.5)])
def test_sample_gap_lognormal(kind, median):
    r = random.Random(3)
    g = [pace.sample_gap(kind, 1.0, r) for _ in range(4000)]
    assert all(x > 0 for x in g)
    assert 0.9 * median <= statistics.median(g) <= 1.1 * median
    cv = statistics.pstdev(g) / statistics.mean(g)
    assert 0.3 <= cv <= 0.6, cv  # sigma 0.4 -> CV ~0.42; D1 wants CV >= 0.3
    g2 = [pace.sample_gap(kind, 2.0, r) for _ in range(4000)]
    assert 1.8 * median <= statistics.median(g2) <= 2.2 * median


# ---- Pacer ------------------------------------------------------------------
def test_first_act_does_not_wait(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    assert p.next_allowed("example.com") == 0.0
    assert p.before("example.com") == 0
    assert sum(ft.slept) == 0


def test_after_then_before_sleeps_until_next_allowed(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    t0 = ft.t
    gap = p.after("open", "example.com")
    assert gap > 0
    assert p.next_allowed("example.com") == pytest.approx(t0 + gap)
    ft.t += 0.5
    waited = p.before("example.com")
    assert waited == pytest.approx(gap - 0.5, abs=1e-6)
    assert sum(ft.slept) == pytest.approx(gap - 0.5, abs=1e-6)
    assert ft.t >= t0 + gap - 1e-6


def test_no_wait_once_gap_elapsed(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    gap = p.after("act", "example.com")
    ft.t += gap + 1
    assert p.before("example.com") == 0
    assert sum(ft.slept) == 0


def test_domains_are_independent(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    p.after("open", "a.com")
    assert p.before("b.com") == 0


def test_cross_domain_act_sets_landed_domain(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    t0 = ft.t
    p.after("act", "baylandsgolflinks.com", landed_domain="cityofpaloalto.ezlinksgolf.com")
    assert p.next_allowed("baylandsgolflinks.com") > t0
    assert p.next_allowed("cityofpaloalto.ezlinksgolf.com") > t0
    assert p.before("cityofpaloalto.ezlinksgolf.com") > 0


def test_state_persists_across_instances(tmp_path):
    ft = FakeTime()
    gap = mk(tmp_path, ft, seed=1).after("open", "example.com")
    p2 = mk(tmp_path, ft, seed=2)
    assert p2.next_allowed("example.com") == pytest.approx(ft.t + gap)
    assert p2.before("example.com") == pytest.approx(gap, abs=1e-6)
    json.loads((tmp_path / "pacing.json").read_text())  # valid JSON on disk


def test_empty_state_file_is_fresh_state(tmp_path):
    (tmp_path / "pacing.json").write_text("")
    assert mk(tmp_path, FakeTime()).before("example.com") == 0


def test_invalid_state_file_raises_and_is_kept(tmp_path):
    """A hand-edit typo must not erase the user's caps or a 429 hold (review R2-1)."""
    path, bad = tmp_path / "pacing.json", '{"caps": {"*": {"1m": 5,}}, "next": {"example.com": 9e12}}'
    path.write_text(bad)
    ft = FakeTime()
    with pytest.raises(ValueError, match="not valid JSON.*fix or delete it"):
        mk(tmp_path, ft).before("example.com")
    assert path.read_text() == bad and ft.slept == []


def test_gap_medians(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft, seed=5)
    opens = [p.after("open", "example.com") for _ in range(600)]
    acts = [p.after("act", "example.com") for _ in range(600)]
    assert 4.4 <= statistics.median(opens) <= 5.6
    assert 2.2 <= statistics.median(acts) <= 2.8


def test_challenge_multiplier_doubles_caps_at_4_and_scales_gaps(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft, seed=9)
    assert p.multiplier() == 1.0
    assert p.challenge() == 2.0
    assert mk(tmp_path, ft).multiplier() == 2.0, "multiplier must be persisted"
    assert p.challenge() == 4.0
    assert p.challenge() == 4.0
    acts = [p.after("act", "example.com") for _ in range(600)]
    assert 8.8 <= statistics.median(acts) <= 11.2  # 2.5 s x 4


def test_multiplier_decays_after_24h_without_challenge(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    p.challenge()
    ft.t += DAY - 60
    assert p.multiplier() == 2.0
    ft.t += 120
    assert p.multiplier() == 1.0
    assert mk(tmp_path, ft).multiplier() == 1.0
    assert p.challenge() == 2.0, "after decay a new challenge starts from 1 again"


def test_recent_challenge_resets_decay_window(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    p.challenge()
    ft.t += DAY - 3600
    p.challenge()  # -> 4
    ft.t += 7200  # 25 h after the first, 1 h after the second
    assert p.multiplier() == 4.0


@pytest.mark.parametrize("dom", ["127.0.0.1", "localhost"])
def test_localhost_never_sleeps(tmp_path, dom):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    p.after("open", dom)
    assert p.before(dom) == 0
    assert ft.slept == []


def test_abx_pace_0_never_sleeps(tmp_path):
    ft = FakeTime()
    mk(tmp_path, ft).after("open", "example.com")
    p = mk(tmp_path, ft, env={"ABX_PACE": "0"})
    assert p.before("example.com") == 0
    assert ft.slept == []


# ---- HTTP 429/503 backoff (#13, TELLS D12) ------------------------------------------------------------------------
# Retry-After is not readable without the Network domain, so the backoff is conservative: 120 s x 2^(n-1) for the n-th
# consecutive 429/503 on a domain, capped at 30 min, +0-20 % jitter; a normal response resets n.
@pytest.mark.parametrize("status", [429, 503])
def test_backoff_holds_the_domain(tmp_path, status):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    t0 = ft.t
    p.after("open", "example.com")
    wait = p.response("example.com", status)
    assert 120 <= wait <= 144
    assert p.next_allowed("example.com") == pytest.approx(t0 + wait)
    assert p.before("example.com") == pytest.approx(wait, abs=1e-6)
    assert ft.t >= t0 + 120


@pytest.mark.parametrize("status", [0, 200, 204, 301, 404, 500, 502])
def test_other_statuses_do_not_back_off(tmp_path, status):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    gap = p.after("open", "example.com")
    assert p.response("example.com", status) == 0
    assert p.next_allowed("example.com") == pytest.approx(ft.t + gap)


def test_backoff_doubles_per_consecutive_429_and_caps(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    waits = []
    for _ in range(8):
        waits.append(p.response("example.com", 429))
        ft.t += waits[-1]
    for n, w in enumerate(waits[:4]):
        assert 120 * 2 ** n <= w <= 1.2 * 120 * 2 ** n, (n, w)
    assert all(1800 <= w <= 1.2 * 1800 for w in waits[5:]), waits


def test_normal_response_resets_backoff(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("example.com", 429)
    ft.t += p.response("example.com", 429)
    assert p.response("example.com", 200) == 0
    assert 120 <= p.response("example.com", 429) <= 144


@pytest.mark.parametrize("paced_on", ["b.com", "a.com"], ids=["open-b.com", "click-on-a.com-lands-on-b.com"])
def test_a_normal_status_on_another_domain_keeps_the_streak(tmp_path, paced_on):
    """#175: b.com answers 429, then `back` to a.com is paced on b.com (its error page) and lands on a.com with 200.
    Only a.com answered, so b.com's streak goes on and its next 429 waits the doubled 240-288 s, not 120 s again."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response(paced_on, 429, "b.com")
    assert p.response("b.com", 200, "a.com") == 0
    assert 240 <= p.response(paced_on, 429, "b.com") <= 288


def test_a_normal_status_ends_the_landed_domains_streak(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("a.com", 429)
    assert p.response("b.com", 200, "a.com") == 0
    assert 120 <= p.response("a.com", 429) <= 144


def test_a_normal_status_after_an_open_ends_the_opened_domains_streak(tmp_path):
    """#175 V1 (r1-verifier/redirect-growth.txt): every `open twitter.com` redirects to x.com. twitter.com answered
    too, with the redirect, so x.com's 200 ends both streaks and the next 429 waits 120-144 s again, not the doubled
    time."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("twitter.com", 429, "x.com", kind="open")
    assert p.response("twitter.com", 200, "x.com", kind="open") == 0
    assert 120 <= p.response("twitter.com", 429, "x.com", kind="open") <= 144


def test_a_normal_status_after_a_click_from_a_normal_page_ends_its_streak(tmp_path):
    """#175 V2 (r2-verifier/growth.txt): each click on list.com's results page (HTTP 200) opens a result in a new tab,
    and `abx back` closes that tab without an act, so list.com never lands again. A result's 429 holds list.com too;
    the next result's 200 ends list.com's streak as well, so a later 429 waits 120-144 s again, not the doubled time."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("list.com", 429, "result.com", start_status=200)
    assert p.response("list.com", 200, "result.com", start_status=200) == 0
    assert 120 <= p.response("list.com", 429, "result.com", start_status=200) <= 144


def test_backoff_is_per_domain_and_persisted(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("a.com", 429)
    assert p.before("b.com") == 0
    assert 240 <= mk(tmp_path, ft, seed=7).response("a.com", 503) <= 288, "count must persist across processes"
    assert "a.com" in json.loads((tmp_path / "pacing.json").read_text())["next"]


def test_backoff_never_shortens_a_later_slot(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("example.com", 429)
    later = p.next_allowed("example.com") + 10_000
    with p._state() as st:
        st["next"]["example.com"] = later
    p.response("example.com", 429)
    assert p.next_allowed("example.com") == later


@pytest.mark.parametrize("dom,env", [("127.0.0.1", {}), ("localhost", {}), ("example.com", {"ABX_PACE": "0"})])
def test_backoff_skipped_where_pacing_is(tmp_path, dom, env):
    ft = FakeTime()
    p = mk(tmp_path, ft, env=env)
    assert p.response(dom, 429) == 0
    assert p.before(dom) == 0
    assert ft.slept == []


def test_wait_is_announced_before_sleeping(tmp_path, capsys):
    ft = FakeTime()
    seen = []
    p = pace.Pacer(tmp_path / "pacing.json", clock=ft.clock, rng=random.Random(0), env={},
                   sleep=lambda s: (seen.append(capsys.readouterr().err), ft.sleep(s)))
    wait = p.response("example.com", 429)
    p.before("example.com")
    assert seen and f"paced: waiting {wait:.1f}s" in seen[0]


# ---- per-window caps (#12, TELLS D1) -------------------------------------------------------------------------------
# Every act slot on a domain is recorded; before() also waits until no capped window (10s/1m/10m/1h/24h by default,
# overridable in pacing.json "caps": {"*": {...}, "<domain>": {...}}, null = off) would hold more than its cap.
def set_caps(p, caps):
    with p._state() as st:
        st["caps"] = caps


def test_default_caps():
    assert pace.DEFAULT_CAPS == {"10s": 5, "1m": 20, "10m": 120, "1h": 400, "24h": 2000}


@pytest.mark.parametrize("key,secs", [("10s", 10), ("1m", 60), ("10m", 600), ("1h", 3600), ("24h", 86400), ("90s", 90)])
def test_window_seconds(key, secs):
    assert pace.window_s(key) == secs


@pytest.mark.parametrize("key", ["10", "1d", "m", "-1m", "1.5h", ""])
def test_bad_window_key_raises(key):
    with pytest.raises(ValueError, match="pacing.json caps"):
        pace.window_s(key)


def test_cap_hit_waits_until_the_window_frees(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    set_caps(p, {"*": {"20s": 2}})
    t0 = ft.t
    assert p.before("example.com") == 0
    ft.t += p.after("open", "example.com")
    ft.t += p.before("example.com")  # gap only (< 20 s apart)
    assert ft.t - t0 < 20
    ft.t += p.after("open", "example.com")
    assert p.cap is None
    p.before("example.com")
    assert ft.t == pytest.approx(t0 + 20, abs=1e-6), "third act waits until the first one leaves the 20 s window"
    assert p.cap == "2/20s"


def test_cap_wait_is_announced_before_sleeping(tmp_path, capsys):
    ft = FakeTime()
    seen = []
    p = pace.Pacer(tmp_path / "pacing.json", clock=ft.clock, rng=random.Random(0), env={},
                   sleep=lambda s: (seen.append(capsys.readouterr().err), ft.sleep(s)))
    set_caps(p, {"*": {"1m": 1}})
    p.before("example.com")
    wait = p.before("example.com")
    assert seen and f"paced: waiting {wait:.1f}s (cap 1 per 1m on example.com)" in seen[-1]


def test_default_caps_never_exceeded(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft, seed=4)
    slots = []
    for _ in range(450):  # back-to-back acts with no dwell: only the gap and the caps slow them down
        ft.t += p.before("example.com")
        slots.append(ft.t)
        ft.t += 0.2
        p.after("act", "example.com")
    for key, cap in pace.DEFAULT_CAPS.items():
        w = pace.window_s(key)
        worst = max(sum(1 for s in slots if t <= s < t + w) for t in slots)
        assert worst <= cap, (key, worst)
    assert sum(1 for s in slots if slots[0] <= s < slots[0] + 600) == 120, "the 10m cap binds"


def test_caps_override_order_and_null_disables(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    set_caps(p, {"*": {"10s": 50, "1m": 50}, "a.com": {"1m": 1, "24h": None}})
    assert p.caps("a.com") == {"10s": 50, "1m": 1, "10m": 120, "1h": 400}
    assert p.caps("b.com") == {"10s": 50, "1m": 50, "10m": 120, "1h": 400, "24h": 2000}
    t0 = ft.t
    p.before("a.com")
    p.before("b.com")
    assert p.before("b.com") < 60, "b.com is not capped at 1/1m"
    assert p.before("a.com") > 0 and p.cap == "1/1m"
    assert ft.t == pytest.approx(t0 + 60, abs=1e-6), "a.com waits until its first act leaves the 1m window"


def test_history_persists_and_is_pruned(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    set_caps(p, {"*": {"1h": 1}, "example.com": {"24h": None}})
    p.before("example.com")
    assert mk(tmp_path, ft, seed=3).before("example.com") == pytest.approx(3600, abs=1e-6), "history shared on disk"
    ft.t += 3 * 3600
    p.before("example.com")
    hist = json.loads((tmp_path / "pacing.json").read_text())["hist"]["example.com"]
    assert hist == [ft.t], "entries older than the longest window (1h here) are dropped"


def test_landed_domain_is_counted(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    set_caps(p, {"*": {"1m": 1}})
    p.before("a.com")
    p.after("act", "a.com", landed_domain="b.com")
    ft.t += 10
    assert p.before("b.com") >= 50 - 1e-6 and p.cap == "1/1m"


@pytest.mark.parametrize("dom,env", [("127.0.0.1", {}), ("localhost", {}), ("example.com", {"ABX_PACE": "0"})])
def test_caps_skipped_where_pacing_is(tmp_path, dom, env):
    ft = FakeTime()
    p = mk(tmp_path, ft, env=env)
    set_caps(p, {"*": {"1h": 1}})
    for _ in range(3):
        assert p.before(dom) == 0
        p.after("act", dom)
    assert ft.slept == []


@pytest.mark.parametrize("bad", [0, -1, 1.5, "5", True])
def test_bad_cap_value_raises(tmp_path, bad):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    set_caps(p, {"*": {"1m": bad}})
    with pytest.raises(ValueError, match="pacing.json caps"):
        p.before("example.com")


# ---- #108: an act landing on a held domain keeps the hold -------------------------------------------------------
def test_landing_on_a_held_domain_keeps_its_hold(tmp_path):
    """An act paced on a.com that lands on b.com, while b.com is under a 429 hold, must not replace the hold with a
    plain act gap (the early retry DECISIONS.md #13 exists to prevent)."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    t0 = ft.t
    hold = p.response("b.com", 429)
    assert hold >= 120
    p.before("a.com")
    p.after("act", "a.com", landed_domain="b.com")
    assert p.next_allowed("b.com") == pytest.approx(t0 + hold, abs=1e-6)
    assert p.before("b.com") == pytest.approx(hold, abs=1e-6)


def test_landing_on_a_free_domain_still_sets_its_gap(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    gap = p.after("act", "a.com", landed_domain="b.com")
    assert p.next_allowed("b.com") == pytest.approx(ft.t + gap, abs=1e-6)
    assert p.next_allowed("a.com") == pytest.approx(ft.t + gap, abs=1e-6)


# ---- #114: agents on one domain take turns; after() keeps a slot another agent put there --------------------------
def agents(path, ft, seed=0, n=2):
    """n agents' Pacers on one pacing.json. Each agent sleeps in its own process, so a wait does not move the shared
    clock: the test moves it, and an agent's slot is the time it called before() plus what before() returned."""
    return [pace.Pacer(path, clock=ft.clock, sleep=lambda s: None, rng=random.Random(seed * n + i), env={})
            for i in range(n)]


def test_agents_on_one_domain_keep_a_sampled_gap_between_turns(tmp_path):
    """A acts; B asks for its turn while A's act runs; A's next command must come after B's turn and the gap B drew
    after it, never at the same moment as B."""
    for seed in range(50):
        ft = FakeTime()
        a, b = agents(tmp_path / f"{seed}.json", ft, seed)
        a.before("example.com")
        ft.t += 0.1
        slot_b = ft.t + b.before("example.com")
        b_gap_end = b.next_allowed("example.com")
        ft.t += 0.2
        a.after("act", "example.com")
        ft.t += 0.1
        slot_a = ft.t + a.before("example.com")
        assert slot_a >= b_gap_end - 1e-6, (seed, slot_a - slot_b, b_gap_end - slot_b)


def test_hold_set_during_an_act_survives_its_after(tmp_path):
    """Another agent's 429 on the domain while this act runs must not be cut to an act gap by after() (DECISIONS #13)."""
    ft = FakeTime()
    a, b = agents(tmp_path / "pacing.json", ft)
    a.before("example.com")
    ft.t += 0.3
    held_until = ft.t + b.response("example.com", 429)
    ft.t += 0.3
    a.after("act", "example.com")
    assert a.next_allowed("example.com") == pytest.approx(held_until, abs=1e-6)
    assert a.before("example.com") == pytest.approx(held_until - ft.t, abs=1e-6)


def test_single_agent_next_slot_is_the_gap_after_its_act(tmp_path):
    """after() replaces the slot its own before() reserved: the next slot is the sampled gap after the act ends, not
    the later of that and the reservation (which would skew D1's lognormal gaps upward)."""
    reservation_was_later = 0
    for seed in range(50):
        ft = FakeTime()
        p = mk(tmp_path / str(seed), ft, seed=seed)
        p.before("example.com")
        reserved = p.next_allowed("example.com")
        ft.t += 0.3
        gap = p.after("act", "example.com")
        reservation_was_later += reserved > ft.t + gap
        assert p.next_allowed("example.com") == pytest.approx(ft.t + gap, abs=1e-6), seed
    assert reservation_was_later > 0


# ---- #189: a wait longer than the agent can wait out is refused, not slept ---------------------------------------
# The agent's tool kills a command after its timeout (at most 600 s in Claude Code), but a cap or a 429/503 hold can
# ask for hours. Over `max_wait`, before() raises pace.TooLong and writes nothing, so no slot is held for an act that
# never happens and a retry is not pushed a window later. At or under it, before() sleeps as before.
def limited(tmp_path, ft, max_wait=540.0):
    return pace.Pacer(tmp_path / "pacing.json", clock=ft.clock, sleep=ft.sleep, rng=random.Random(0), env={},
                      max_wait=max_wait)


def test_cap_wait_over_the_limit_is_refused_and_writes_nothing(tmp_path):
    ft = FakeTime()
    p = limited(tmp_path, ft)
    set_caps(p, {"*": {"1h": 1}})
    p.before("example.com")
    ft.t += 10
    state = (tmp_path / "pacing.json").read_bytes()
    with pytest.raises(pace.TooLong) as e:
        p.before("example.com")
    assert str(e.value) == "paced: next act on example.com allowed in 3590s (cap 1 per 1h); not waiting"
    assert (tmp_path / "pacing.json").read_bytes() == state
    assert ft.slept == []


def test_backoff_wait_over_the_limit_is_refused_and_names_the_backoff(tmp_path):
    ft = FakeTime()
    p = limited(tmp_path, ft)
    for _ in range(4):
        hold = p.response("example.com", 429)  # the 4th in a row: 960-1152 s
    state = (tmp_path / "pacing.json").read_bytes()
    with pytest.raises(pace.TooLong) as e:
        p.before("example.com")
    assert str(e.value) == f"paced: next act on example.com allowed in {hold:.0f}s (backoff after HTTP 429/503); not waiting"
    assert (tmp_path / "pacing.json").read_bytes() == state
    assert ft.slept == []


def test_wait_at_the_limit_still_sleeps(tmp_path):
    ft = FakeTime()
    p = limited(tmp_path, ft, max_wait=60)
    set_caps(p, {"*": {"1m": 1}})
    t0 = ft.t
    p.before("example.com")
    assert p.before("example.com") == pytest.approx(60, abs=1e-6)
    assert ft.t == pytest.approx(t0 + 60, abs=1e-6) and p.cap == "1/1m"


def test_backoff_wait_is_announced_with_its_reason(tmp_path, capsys):
    ft = FakeTime()
    p = limited(tmp_path, ft)
    wait = p.response("example.com", 429)
    assert p.before("example.com") == pytest.approx(wait, abs=1e-6)
    assert f"paced: waiting {wait:.1f}s (backoff after HTTP 429/503 on example.com)" in capsys.readouterr().err


def test_refused_retries_do_not_push_the_act_back(tmp_path):
    """The #189 reproduction: a user cap of 1 per hour, and the agent's tool kills each command after 600 s, so it
    retries every 600 s. On main each killed wait kept its slot: waits of 3600, 6600, 9600 s and `hist` growing by one
    slot per attempt. Refused waits write nothing, so the act runs as soon as the first slot leaves the window."""
    ft = FakeTime()
    p = limited(tmp_path, ft)
    set_caps(p, {"*": {"1h": 1}})
    t0 = ft.t
    p.before("example.com")
    for _ in range(5):
        ft.t += 600
        with pytest.raises(pace.TooLong):
            p.before("example.com")
    ft.t = t0 + 3600
    assert p.before("example.com") == 0
    assert json.loads((tmp_path / "pacing.json").read_text())["hist"]["example.com"] == [t0, t0 + 3600]


# ---- floor (issue #17: ACCEPTANCE check 11 grades "no two acts on a site closer than the floor") ----------------
class TinyRng:
    def lognormvariate(self, mu, sigma):
        return 0.01


@pytest.mark.parametrize("kind", ["open", "act"])
def test_sample_gap_never_below_floor(kind):
    assert pace.FLOOR_S == 1.0
    assert pace.sample_gap(kind, 1.0, TinyRng()) == pace.FLOOR_S
    assert pace.sample_gap(kind, 2.0, TinyRng()) == 2 * pace.FLOOR_S, "the challenge multiplier scales the floor"


def test_back_to_back_acts_wait_at_least_floor(tmp_path):
    ft = FakeTime()
    p = pace.Pacer(tmp_path / "pacing.json", clock=ft.clock, sleep=ft.sleep, rng=TinyRng(), env={})
    p.after("act", "example.com")
    assert p.before("example.com") == pytest.approx(pace.FLOOR_S)
    assert p.before("example.com") == pytest.approx(pace.FLOOR_S), "a reserved slot is also at least the floor"
