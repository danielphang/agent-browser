"""#114 verifier: real OS processes, real clock (time.time / time.sleep), real fcntl lock on one pacing.json.

Each agent is its own Python process holding a default `pace.Pacer(path, env={})`, exactly as `abx`'s Run does
(cli.py: before(domain) -> act -> after(kind, domain, landed) -> response). No fake clock, no shared objects.
Run it once per pace.py:
    uv run --project <abx project> python e2e_pace.py [trials]

Scenarios (per trial a fresh pacing.json; the coordinator gives every process one absolute start time T):
  turns : A before() at T, acts 0.3 s, after(), next command 0.1 s later (before() again).
          B asks for its turn at T+0.1 s and acts 0.3 s.
          Measures A's second slot minus B's slot (the wall time each before() returned), and A's slot vs the end of
          the gap B reserved.
  three : like turns, plus C asks at T+0.15 s; A's second slot must not come before C's slot.
  hold  : A before() at T, acts 0.3 s; at T+0.1 s agent B records HTTP 429 (response); A after(). A reader process
          reads next_allowed afterwards. Measures how much of B's hold survived A's after().
  redir : A paces a.com at T, B reserves its turn on b.com at T+0.1 s, A's act lands on b.com and after() runs.
          next_allowed(b.com) must stay at or after B's reservation (the #108 rule; must hold on both).
  single: one agent, act 0.3 s; next_allowed after after() must equal act end + the returned gap (no D1 skew).
"""
import json
import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from abx import pace

D = "example.com"


def wait_until(t):
    if time.time() > t:
        print(f"LATE START by {time.time() - t:.3f}s", file=sys.stderr, flush=True)
    while (d := t - time.time()) > 0:
        time.sleep(min(d, 0.05))


def role(name, path, T):
    """One agent's process. Prints one JSON line of what it saw."""
    out = {"role": name}

    def sleep(sec):  # real sleep; first note the turn before() just reserved (works on main's pace.py too)
        out.setdefault("reserved", p.next_allowed(out.get("dom", D)))
        time.sleep(sec)

    p = pace.Pacer(path, env={}, sleep=sleep)
    if name == "A-turns":
        wait_until(T)
        p.before(D)
        out["slot1"] = time.time()
        time.sleep(0.3)
        p.after("act", D)
        time.sleep(0.1)
        p.before(D)
        out["slot2"] = time.time()
    elif name in ("B-turns", "C-turns"):
        wait_until(T + (0.1 if name == "B-turns" else 0.15))
        p.before(D)
        out["slot"] = time.time()
        out.setdefault("reserved", p.next_allowed(D))  # before() did not sleep: nothing else ran yet
        time.sleep(0.3)
        p.after("act", D)
    elif name == "A-hold":
        wait_until(T)
        p.before(D)
        time.sleep(0.3)
        p.after("act", D)
        out["after_at"] = time.time()
    elif name == "B-hold":
        wait_until(T + 0.1)
        w = p.response(D, 429)
        out["held_until"] = time.time() + w
        out["wait"] = w
    elif name == "A-redir":
        wait_until(T)
        p.before("a.com")
        time.sleep(0.3)
        p.after("open", "a.com", "b.com")
    elif name == "B-redir":
        wait_until(T + 0.1)
        out["dom"] = "b.com"
        p.before("b.com")
        out["slot"] = time.time()
        out.setdefault("reserved", p.next_allowed("b.com"))
    elif name == "A-single":
        wait_until(T)
        p.before(D)
        time.sleep(0.3)
        out["gap"] = p.after("act", D)
        out["end"] = time.time()
    elif name == "read":
        out["next"] = {d: p.next_allowed(d) for d in (D, "a.com", "b.com")}
    print(json.dumps(out), flush=True)


def spawn(name, path, T):
    return subprocess.Popen([sys.executable, __file__, "--role", name, str(path), repr(T)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def collect(procs):
    res = {}
    for pr in procs:
        o, e = pr.communicate(timeout=60)
        if pr.returncode:
            raise SystemExit(f"role failed rc={pr.returncode}: {e}")
        r = json.loads(o.strip().splitlines()[-1])
        r["stderr"] = e.strip()
        res[r["role"]] = r
    return res


def batch(scenario, roles, n, tmp):
    T = time.time() + 4.0  # time for every process to start and import (checked: late starts are reported)
    runs = []
    for i in range(n):
        path = tmp / f"{scenario}-{i}.json"
        runs.append((path, [spawn(r, path, T) for r in roles]))
    out = []
    for path, procs in runs:
        r = collect(procs)
        late = [x["stderr"] for x in r.values() if "LATE START" in x["stderr"]]
        if late:
            print(f"{scenario}: {path.name}: {late}")
        r["read"] = collect([spawn("read", path, 0)])["read"]
        out.append(r)
    return out


def main(n):
    tmp = Path(tempfile.mkdtemp(prefix="abx114-"))
    print(f"pace.py: {pace.__file__}")
    print(f"python: {sys.executable}  trials per scenario: {n}  state dir: {tmp}")

    t = batch("turns", ["A-turns", "B-turns"], n, tmp)
    d = [r["A-turns"]["slot2"] - r["B-turns"]["slot"] for r in t]
    inside = [r["A-turns"]["slot2"] - r["B-turns"]["reserved"] for r in t]
    print("turns: per trial A.slot2-B.slot (s) = " + " ".join(f"{x:+.3f}" for x in d))
    print(f"turns: A acted before B {sum(x < 0 for x in d)}/{n}; within 1.0 s of B {sum(abs(x) < 1.0 for x in d)}/{n}; "
          f"inside B's reserved gap (>20 ms early) {sum(x < -0.02 for x in inside)}/{n}; "
          f"closest {min(abs(x) for x in d) * 1000:.0f} ms; median A.slot2-B.slot {statistics.median(d):+.3f} s")

    t = batch("three", ["A-turns", "B-turns", "C-turns"], n, tmp)
    dc = [r["A-turns"]["slot2"] - r["C-turns"]["slot"] for r in t]
    db = [r["A-turns"]["slot2"] - r["B-turns"]["slot"] for r in t]
    print(f"three: A acted before C {sum(x < 0 for x in dc)}/{n}; A acted before B {sum(x < 0 for x in db)}/{n}; "
          f"A within 1.0 s of B or C {sum(min(abs(x), abs(y)) < 1.0 for x, y in zip(db, dc))}/{n}")

    t = batch("hold", ["A-hold", "B-hold"], n, tmp)
    kept = [r["read"]["next"][D] - r["B-hold"]["held_until"] for r in t]
    print("hold: per trial next_allowed - hold end (s) = " + " ".join(f"{x:+.1f}" for x in kept))
    print(f"hold: shortened by more than 50 ms {sum(x < -0.05 for x in kept)}/{n}; worst {min(kept):+.1f} s; "
          f"hold length median {statistics.median(r['B-hold']['wait'] for r in t):.1f} s")

    t = batch("redir", ["A-redir", "B-redir"], n, tmp)
    kb = [r["read"]["next"]["b.com"] - r["B-redir"]["reserved"] for r in t]
    print(f"redir: landed-domain turn shortened {sum(x < -1e-6 for x in kb)}/{n}")

    t = batch("single", ["A-single"], n, tmp)
    err = [r["read"]["next"][D] - (r["A-single"]["end"] + r["A-single"]["gap"]) for r in t]
    gaps = [r["A-single"]["gap"] for r in t]
    print(f"single: |next_allowed - (act end + gap)| max {max(map(abs, err)) * 1000:.1f} ms over {n} "
          f"(the end stamp is taken just after after() returns); gap median {statistics.median(gaps):.3f} s")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--role"]:
        role(sys.argv[2], Path(sys.argv[3]), float(sys.argv[4]))
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
