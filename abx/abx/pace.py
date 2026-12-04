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
# HTTP 429/503 (TELLS D12). Retry-After is not readable without the Network domain, so back off conservatively:
# BACKOFF_S x 2^(n-1) for the n-th consecutive one on a domain, at most BACKOFF_MAX_S, +0-20 % jitter.
BACKOFF_STATUS, BACKOFF_S, BACKOFF_MAX_S = (429, 503), 120.0, 1800.0


def domain_of(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def pace_skipped(domain, env=None):
    env = os.environ if env is None else env
    return domain in ("localhost", "127.0.0.1") or env.get("ABX_PACE") == "0"


def sample_gap(kind, multiplier, rng):
    return rng.lognormvariate(math.log(5.0 if kind == "open" else 2.5), 0.4) * multiplier


class Pacer:
    def __init__(self, state_path, *, clock=time.time, sleep=time.sleep, rng=None, env=None):
        self.path, self.clock, self.sleep = Path(state_path), clock, sleep
        self.rng, self.env = rng or random.Random(), env

    @contextmanager
    def _state(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            try:
                st = json.loads(f.read() or "{}")
            except ValueError:
                st = {}
            st.setdefault("next", {})
            yield st
            f.seek(0)
            f.truncate()
            json.dump(st, f)

    def next_allowed(self, domain):
        with self._state() as st:
            return float(st["next"].get(domain, 0.0))

    def before(self, domain):
        """Wait for this domain's next slot. The slot is reserved under the lock, so agents on one domain take turns."""
        if pace_skipped(domain, self.env):
            return 0
        with self._state() as st:
            now = self.clock()
            slot = max(float(st["next"].get(domain, 0.0)), now)
            st["next"][domain] = slot + sample_gap("act", self._mult(st), self.rng)
        if slot <= now:
            return 0
        print(f"paced: waiting {slot - now:.1f}s", file=sys.stderr, flush=True)
        self.sleep(slot - now)
        return slot - now

    def after(self, kind, domain, landed_domain=None):
        with self._state() as st:
            gap = sample_gap(kind, self._mult(st), self.rng)
            for d in {domain, landed_domain or domain}:
                st["next"][d] = self.clock() + gap
        return gap

    def response(self, domain, status, landed_domain=None, opened=False):
        """A new document came with HTTP `status` after an act paced on `domain` that landed on `landed_domain` (they
        differ after a redirect or a cross-site click). A 429/503 streak counts for the domain that answered, and for
        `domain` too when the act asked it for a URL itself (`opened`: `open`, so a redirect chain started there and a
        retry asks it again). 429/503 holds both domains (never shortening a later slot) for the longest counted wait
        and returns it, so a retry from `domain` cannot reach the 429 server early. Another status ends the counted
        streaks; status 0 (none read) changes nothing."""
        landed = landed_domain or domain
        counted = [d for d in dict.fromkeys((landed, opened and domain)) if d and not pace_skipped(d, self.env)]
        if not (status and counted):
            return 0
        with self._state() as st:
            streak = st.setdefault("backoff", {})
            if status not in BACKOFF_STATUS:
                for d in counted:
                    streak.pop(d, None)
                return 0
            wait = 0
            for d in counted:
                streak[d] = n = streak.get(d, 0) + 1
                wait = max(wait, min(BACKOFF_S * 2 ** (n - 1), BACKOFF_MAX_S) * self.rng.uniform(1.0, 1.2))
            for d in {landed, domain}:
                if d and not pace_skipped(d, self.env):
                    st["next"][d] = max(float(st["next"].get(d, 0.0)), self.clock() + wait)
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
