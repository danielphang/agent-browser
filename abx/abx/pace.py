"""Per-domain pacing between act commands, shared by all agents through a locked JSON file."""
import fcntl
import json
import math
import os
import random
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

DAY = 24 * 3600
FLOOR_S = 1.0  # no gap is shorter (before the challenge multiplier); ACCEPTANCE check 11 grades against it
# HTTP 429/503 (TELLS D12). Retry-After is not readable without the Network domain, so back off conservatively:
# BACKOFF_S x 2^(n-1) for the n-th consecutive one on a domain, at most BACKOFF_MAX_S, +0-20 % jitter.
BACKOFF_STATUS, BACKOFF_S, BACKOFF_MAX_S = (429, 503), 120.0, 1800.0
# Per-window budgets per domain (TELLS D1): at most N act slots in any window. Overridable in pacing.json
# "caps": {"*": {...}, "<domain>": {...}}; a domain's entry beats "*", which beats these; null turns a window off.
DEFAULT_CAPS = {"10s": 5, "1m": 20, "10m": 120, "1h": 400, "24h": 2000}
UNIT_S = {"s": 1, "m": 60, "h": 3600}
# Longest wait the CLI lets an act sleep unless ABX_MAX_WAIT says otherwise (#189): under the agent's tool timeout
# (Claude Code kills a foreground command at 600 s) with time left to launch Chrome and run the act.
MAX_WAIT_S = 540.0


class TooLong(Exception):
    """Pacer.before refused to wait past max_wait; pacing.json is unchanged."""


def domain_of(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def pace_skipped(domain, env=None):
    env = os.environ if env is None else env
    return domain in ("localhost", "127.0.0.1") or env.get("ABX_PACE") == "0"


def window_s(key):
    """'10s' / '1m' / '24h' -> seconds."""
    n, unit = key[:-1], key[-1:]
    if not (n.isdigit() and int(n) > 0 and unit in UNIT_S):
        raise ValueError(f"pacing.json caps: bad window {key!r} (use e.g. 10s, 1m, 24h)")
    return int(n) * UNIT_S[unit]


def sample_gap(kind, multiplier, rng):
    return max(FLOOR_S, rng.lognormvariate(math.log(5.0 if kind == "open" else 2.5), 0.4)) * multiplier


class Pacer:
    def __init__(self, state_path, *, clock=time.time, sleep=time.sleep, rng=None, env=None, max_wait=math.inf):
        self.path, self.clock, self.sleep = Path(state_path), clock, sleep
        self.rng, self.env, self.max_wait = rng or random.Random(), env, max_wait
        self.cap = None  # the cap that made the last before() wait, e.g. "20/1m"
        self._reserved = None

    @contextmanager
    def _state(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            try:
                st = json.loads(f.read() or "{}")
            except ValueError as e:  # never rewrite it: it holds the user's caps and the 429/503 holds
                raise ValueError(f"{self.path} is not valid JSON ({e}); fix or delete it") from None
            st.setdefault("next", {})
            yield st
            f.seek(0)
            f.truncate()
            json.dump(st, f)

    def next_allowed(self, domain):
        with self._state() as st:
            return float(st["next"].get(domain, 0.0))

    def caps(self, domain):
        with self._state() as st:
            return self._caps(st, domain)

    def _caps(self, st, domain):
        caps = st.get("caps", {})
        merged = {k: v for k, v in {**DEFAULT_CAPS, **caps.get("*", {}), **caps.get(domain, {})}.items() if v is not None}
        for k, v in merged.items():
            window_s(k)  # a bad window key raises here
            if not (type(v) is int and v > 0):
                raise ValueError(f"pacing.json caps: {k!r} must be a positive whole number or null, not {v!r}")
        return merged

    def _record(self, st, domain, t):
        """Add an act slot to the domain's history, dropping what no window of its caps can still see."""
        oldest = self.clock() - max(map(window_s, self._caps(st, domain)), default=0)
        hist = st.setdefault("hist", {})
        hist[domain] = [x for x in hist.get(domain, []) if x > oldest] + [t]

    def before(self, domain):
        """Wait for this domain's next slot: its gap, and room in every capped window. The slot is reserved under the
        lock, so agents on one domain take turns. A wait over max_wait raises TooLong before anything is written: a
        killed wait would keep its slot for an act that never happened (#189)."""
        self.cap = self._reserved = None
        if pace_skipped(domain, self.env):
            return 0
        with self._state() as st:
            now = self.clock()
            slot = max(float(st["next"].get(domain, 0.0)), now)
            hist = sorted(st.get("hist", {}).get(domain, []))
            for key, cap in self._caps(st, domain).items():
                # the cap-th most recent slot must have left the window (counts later slots too: errs toward waiting)
                if len(hist) >= cap and (free := hist[-cap] + window_s(key)) > slot:
                    slot, self.cap = free, f"{cap}/{key}"
            why = (f"cap {self.cap.replace('/', ' per ')}" if self.cap
                   else "backoff after HTTP 429/503" if st.get("backoff", {}).get(domain) else "")
            if slot - now > self.max_wait:
                raise TooLong(f"paced: next act on {domain} allowed in {slot - now:.0f}s{f' ({why})' if why else ''}; "
                              "not waiting")
            st["next"][domain] = slot + sample_gap("act", self._mult(st), self.rng)
            self._reserved = (domain, st["next"][domain])
            self._record(st, domain, slot)
        if slot <= now:
            return 0
        print(f"paced: waiting {slot - now:.1f}s{f' ({why} on {domain})' if why else ''}", file=sys.stderr, flush=True)
        self.sleep(slot - now)
        return slot - now

    def after(self, kind, domain, landed_domain=None):
        """The next slot is the gap after this act. It replaces only what this Pacer's before() reserved; a later slot
        another agent put there meanwhile (its turn, a 429/503 hold) is kept (#108, #114)."""
        with self._state() as st:
            gap, now = sample_gap(kind, self._mult(st), self.rng), self.clock()
            for d in dict.fromkeys((domain, landed_domain or domain)):
                slot = float(st["next"].get(d, 0.0))
                st["next"][d] = now + gap if (d, slot) == self._reserved else max(slot, now + gap)
                if d != domain and not pace_skipped(d, self.env):
                    self._record(st, d, now)  # the act loaded a page there too
        return gap

    def response(self, domain, status, landed_domain=None, kind="act", start_status=0):
        """A new document came with HTTP `status` after an act of `kind` paced on `domain` that started on a page with
        HTTP status `start_status` (0: none) and landed on `landed_domain` (they differ after a redirect or a cross-site
        click). 429/503: hold both (never shortening a later slot) and return the longest wait. Anything else returns 0
        and ends the backoff streak of `landed_domain or domain`, and of `domain` too unless an act other than `open`
        started on a page with no normal answer (`start_status` 0, 429 or 503), such as a click on `domain`'s own 429
        page, which asked `domain` nothing (#175). An `open` asked `domain`, and a link on a page it answered may lead
        through its redirect, as a 429 hold of it assumes (#175 V1, V2)."""
        domains = [d for d in dict.fromkeys((domain, landed_domain)) if d and not pace_skipped(d, self.env)]
        if not domains:
            return 0
        wait = 0
        with self._state() as st:
            streak = st.setdefault("backoff", {})
            if status not in BACKOFF_STATUS:
                streak.pop(landed_domain or domain, None)
                if kind == "open" or start_status not in (0, *BACKOFF_STATUS):
                    streak.pop(domain, None)
                return 0
            for d in domains:
                streak[d] = n = streak.get(d, 0) + 1
                w = min(BACKOFF_S * 2 ** (n - 1), BACKOFF_MAX_S) * self.rng.uniform(1.0, 1.2)
                st["next"][d] = max(float(st["next"].get(d, 0.0)), self.clock() + w)
                wait = max(wait, w)
        return wait

    def multiplier(self):
        with self._state() as st:
            return self._mult(st)

    def _mult(self, st):
        return float(st.get("mult", 1.0)) if self.clock() - st.get("last_challenge", 0) < DAY else 1.0

    def challenge(self):
        with self._state() as st:
            st["mult"], st["last_challenge"] = min(self._mult(st) * 2, 4.0), self.clock()
            return st["mult"]
