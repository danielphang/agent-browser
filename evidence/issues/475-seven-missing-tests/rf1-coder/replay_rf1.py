"""#475 coder fix round 1 (V475-1), from r1-verifier/replay_v.py: run the branch's two new t_abx.py checks, with t_abx.py's own `check`, on the logs of several
recorded integration runs, and on copies of one run with broken behaviour written in. No Chrome, server or port: `abx`
returns the recorded commands from transcript.txt, and LOG / HDRLOG point at the recorded probe and header logs.

    uv run --project abx python replay_v.py <harness t_abx.py> <empty scratch dir> <recorded run dir>...

Per settle run it also prints what bounds the check: how many probe lines fall between the last key and the end of
`type` (+300 ms), how long after the last key the first of them came, and the counts in the last line before the
last key (the line a stricter baseline would use).

The V475-1 variants add 3 mousemoves to the settle run's first probe line after the last key and every later line of
that load (moves sent before that line was posted) and want FAIL: settle1 of the base run (first line 219 ms after
the last key) and settle2 (5 ms after).
"""
import copy
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

HARNESS, OUT, RUNS = Path(sys.argv[1]), Path(sys.argv[2]), [Path(p) for p in sys.argv[3:]]
NAV = "nav headers: an `open` from a loaded page"
SETTLE = "type --settle: in those runs the probe's mousemove"
MOVED = re.compile(r"'moved': (\[.*?\]\])")
ENTRY = re.compile(r"^\$ abx (.*?)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]\n--- stdout\n(.*?)--- stderr\n",
                   re.M | re.S)


def load(port, scratch):
    sys.argv = [str(HARNESS)]
    os.environ.update(ABX_IT_BASE=str(scratch), ABX_IT_WEB_PORT=str(port), ABX_IT_CDP_PORT="9399")
    spec = importlib.util.spec_from_file_location(f"t_abx_v{port}_{scratch.name}", HARNESS)
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    return t


def entries_of(run):
    text = (run / "transcript.txt").read_text()
    return [(a, int(c), float(s), float(t0), out) for a, c, s, t0, out in ENTRY.findall(text)]


def replay(run, hdrlog, probe, label):
    entries = entries_of(run)
    port = int(re.search(r"127\.0\.0\.1:(\d+)/", entries[0][0]).group(1))
    t = load(port, OUT / f"{run.parent.parent.name}-{run.parent.name}-{label}")
    start = next(i for i, e in enumerate(entries) if e[0].startswith("open ") and e[0].endswith("tag=settle0"))
    queue = entries[start:start + 12]

    def abx(*a, **kw):
        argv, code, secs, t0, out = queue.pop(0)
        assert argv.split()[0] == a[0], (argv, a)
        return t.R(a, code, out, "", t0, t0 + secs)
    t.abx, t.LOG, t.HDRLOG = abx, probe, hdrlog
    stale_i = next(i for i, e in enumerate(entries) if e[0].endswith("/index.html?tag=stale"))
    before = entries[stale_i - 1]
    print(f"### {run} [{label}] web port {port}")
    print(f"  command before the stale open: abx {before[0]} -> {before[4].strip().splitlines()[-1][:90]!r}")
    t.nav_headers_checks()
    t.check_type_settle()
    got = {name: status for status, name, *_ in t.RESULTS}
    for status, name, detail, _ in t.RESULTS:
        if name.startswith((NAV, SETTLE)):
            print(f"  {status} {name[:70]}… — {detail[:400]}")
            if name.startswith(SETTLE):
                print("  moved per run:", MOVED.findall(detail))
    bounds(t, entries[start:start + 12])
    return got


def bounds(t, entries):
    for i in range(3):
        argv, code, secs, t0, out = entries[4 * i + 2]
        r = t.R(tuple(argv.split()), code, out, "", t0, t0 + secs)
        tag = f"settle{i}"
        last = max(k["wall"] for k in t.keys_in(r))
        rows = sorted((l for l in t.lines() if l.get("tag") == tag and "pid" in l), key=lambda l: l["wall"])
        window = [l for l in rows if last <= l["wall"] <= r.t1 * 1000 + 300]
        prior = [l for l in rows if l["wall"] < last]
        c = lambda l: [l["x"]["mmEv"], l["x"]["wheels"], l["x"]["scrolls"]]
        print(f"  {tag}: lines in window {len(window)}; first {window[0]['wall'] - last} ms after the last key; type "
              f"ended {round(r.t1 * 1000 - last)} ms after it; counts last line before the last key "
              f"{c(prior[-1]) if prior else None}, first after {c(window[0])}, last {c(window[-1])}")


def main():
    results = {}
    for run in RUNS:
        results[str(run)] = replay(run, run / "headers.jsonl", run / "probe-abx.jsonl", "recorded")
    ok = all(st[n] == "PASS" for st in results.values() for n in st if n.startswith((NAV, SETTLE)))

    base = RUNS[-1]
    broken = []
    hdr = OUT / "headers-referer-only.jsonl"
    with (base / "headers.jsonl").open() as src, hdr.open("w") as dst:
        for line in src:
            rec = json.loads(line)
            if rec.get("path") == "/index.html?tag=stale":
                rec["headers"].append(["Referer", "http://127.0.0.1:8771/page2.html?tag=p2"])
            dst.write(json.dumps(rec) + "\n")
    broken.append(("Referer added to the stale open, Sec-Fetch-Site left none", hdr, base / "probe-abx.jsonl", NAV,
                   "FAIL"))

    entries = entries_of(base)
    start = next(i for i, e in enumerate(entries) if e[0].startswith("open ") and e[0].endswith("tag=settle0"))
    rows = [json.loads(line) for line in (base / "probe-abx.jsonl").read_text().splitlines() if line.strip()]
    s2 = sorted((r for r in rows if r.get("tag") == "settle2" and "pid" in r), key=lambda r: r["wall"])
    argv, code, secs, t0, _ = entries[start + 10]
    t1_ms = (t0 + secs) * 1000
    last_key = max(k["wall"] for r in s2 for k in r["x"]["keys"])
    first_after = next(r for r in s2 if r["wall"] >= last_key)

    def variant(name, mutate, want):
        path = OUT / f"probe-{name}.jsonl"
        extra = [mutate(copy.deepcopy(r)) for r in rows]
        path.write_text("".join(json.dumps(r) + "\n" for r in extra if r is not None))
        broken.append((name, base / "headers.jsonl", path, SETTLE, want))

    scrolled = copy.deepcopy(first_after)
    scrolled["wall"] = round(last_key + 600)  # a scroll 450 ms after the last key, posted by the probe's 150 ms kick
    scrolled["x"]["scrolls"] += 1
    rows.append(scrolled)
    variant("one-scroll-posted-600ms-after-the-last-key", lambda r: r, "FAIL")
    rows.pop()
    appended = copy.deepcopy(first_after)
    appended["wall"] = round(t1_ms + 250)
    appended["x"]["mmEv"] += 1
    rows.append(appended)
    variant("one-mousemove-posted-250ms-after-type-returned", lambda r: r, "FAIL")
    rows.pop()

    for i in (1, 2):
        run = sorted((r for r in rows if r.get("tag") == f"settle{i}" and "pid" in r), key=lambda r: r["wall"])
        key = max(k["wall"] for r in run for k in r["x"]["keys"])
        first = next(r for r in run if r["wall"] >= key)

        def blind(r, first=first):
            if r.get("pid") == first["pid"] and r["wall"] >= first["wall"]:
                r["x"]["mmEv"] += 3
            return r
        variant(f"settle{i}-three-mousemoves-before-the-first-line-after-the-last-key-"
                f"{first['wall'] - key}ms", blind, "FAIL")

    for label, hdrlog, probe, name, want in broken:
        got = replay(base, hdrlog, probe, label)
        new = next(n for n in got if n.startswith(name))
        others = {n: s for n, s in got.items() if n.startswith((NAV, SETTLE, "nav headers", "type --settle"))
                  and n != new}
        good = got[new] == want and all(s in ("PASS", "INFO") for s in others.values())
        ok &= good
        print(f"  => {label}: new check {got[new]} (want {want}); other nav/settle checks "
              f"{sorted(set(others.values()))}: {'OK' if good else 'UNEXPECTED'}")
    print("RESULT: " + ("as expected" if ok else "UNEXPECTED: see above"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
