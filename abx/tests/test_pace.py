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


# ---- #78: an act on one domain that lands on another 429 site -------------------------------------------------------
def test_backoff_after_landing_elsewhere_counts_only_the_landed_domain(tmp_path):
    """R3-1: the act domain is held at least as long as the landed one (a retry from it would reach the 429 server,
    R2-1), but it never builds a streak of its own, and the wait returned is the landed domain's."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    w1 = p.response("search.test", 429, "busy0.test")
    w2 = p.response("search.test", 429, "busy1.test")
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert st["backoff"] == {"busy0.test": 1, "busy1.test": 1}
    assert 120 <= w1 <= 144 and 120 <= w2 <= 144, "each landed site is on its first 429"
    assert p.next_allowed("busy1.test") == pytest.approx(ft.t + w2)
    assert p.next_allowed("search.test") == pytest.approx(ft.t + max(w1, w2))


def test_landed_429_never_shortens_the_act_domains_own_hold(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    for _ in range(3):
        p.response("a.test", 429)  # a.test itself rate-limited three times: ~8 min
    own = p.next_allowed("a.test")
    p.response("a.test", 429, "b.test")
    assert p.next_allowed("a.test") == own
    assert json.loads((tmp_path / "pacing.json").read_text())["backoff"] == {"a.test": 3, "b.test": 1}


def test_normal_landing_elsewhere_keeps_the_act_domains_streak(tmp_path):
    """A 200 from b.test says nothing about a.test's own rate limit."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("a.test", 429)
    assert p.response("a.test", 200, "b.test") == 0
    assert 240 <= p.response("a.test", 429) <= 288


def test_unknown_status_keeps_the_streak(tmp_path):
    """R3-3 / R2-2: status 0 means no status was read (a timed-out read, a file: page); it must not end a 429 streak,
    so the next real 429 still doubles."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("example.com", 429)
    assert p.response("example.com", 0) == 0
    assert 240 <= p.response("example.com", 429) <= 288


def test_open_redirecting_to_a_new_429_host_each_time_still_escalates_the_opened_domain(tmp_path):
    """#78 r1-verifier V1 (evidence/issues/78-cross-site-429-hold/r1-verifier/main-vs-branch-edge.txt, E3): `open a.test`
    redirected by a.test to a different host on every try, each answering 429. The act asked a.test itself, so a.test
    keeps its own streak and its hold doubles (D12: no retry every ~2 min against a rate-limiting origin)."""
    ft = FakeTime()
    p = mk(tmp_path, ft)
    holds = []
    for i in range(3):
        w = p.response("a.test", 429, f"cdn{i}.a-edge.test", opened=True)
        holds.append(p.next_allowed("a.test") - ft.t)
        assert w == pytest.approx(holds[-1])
        ft.t += w + 1
    assert 120 <= holds[0] <= 144 and 240 <= holds[1] <= 288 and 480 <= holds[2] <= 576
    assert json.loads((tmp_path / "pacing.json").read_text())["backoff"]["a.test"] == 3


def test_open_redirect_ending_in_a_normal_status_ends_the_opened_domains_streak(tmp_path):
    ft = FakeTime()
    p = mk(tmp_path, ft)
    ft.t += p.response("a.test", 429) + 1
    assert p.response("a.test", 200, "b.test", opened=True) == 0
    assert 120 <= p.response("a.test", 429) <= 144
