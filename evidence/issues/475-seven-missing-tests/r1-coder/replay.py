"""#475: replay the branch's stealth-check/t_abx.py `nav_headers_checks` and `check_type_settle` on the logs of a
recorded integration run, with no Chrome, server or port: `abx` returns the recorded commands from transcript.txt,
the header and probe logs are the recorded files, and `check` collects each line.

Each runs twice: on the recorded logs, then on a copy with the broken behaviour written in. The nav-header copy gives
the `open` of index.html?tag=stale the headers of a navigation the page started (Sec-Fetch-Site same-origin, a Referer).
The settle copy adds a probe line during `type --settle` on settle1 with 5 more mousemoves and 1 more wheel.

    uv run --project abx python evidence/issues/475-seven-missing-tests/r1-coder/replay.py <recorded integration dir> \
        <empty scratch dir>
"""
import copy
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HARNESS = ROOT / "stealth-check" / "t_abx.py"
RUN_DIR, OUT = Path(sys.argv[1]), Path(sys.argv[2])
NEW_NAV = "nav headers: an `open` from a loaded page"
NEW_SETTLE = "type --settle: in those runs the probe's mousemove"


def load(scratch):
    sys.argv = [str(HARNESS)]
    os.environ.update(ABX_IT_BASE=str(scratch), ABX_IT_WEB_PORT="8771", ABX_IT_CDP_PORT="9335")
    spec = importlib.util.spec_from_file_location("t_abx_replay", HARNESS)
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    t.seen = []
    t.check = lambda name, ok, detail="", design="", **kw: t.seen.append((name, bool(ok), str(detail))) or ok
    return t


def transcript(path):
    entry = re.compile(r"^\$ abx (.*?)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]\n--- stdout\n(.*?)--- stderr\n",
                       re.M | re.S)
    return [(argv, int(code), float(secs), float(t0), out) for argv, code, secs, t0, out in entry.findall(path.read_text())]


def show(label, t, names):
    print(f"## {label}")
    for name, ok, detail in t.seen:
        if name.startswith(names):
            print(f"{'PASS' if ok else 'FAIL'} {name[:110]}")
            print(f"     detail: {detail}")
    return {name: ok for name, ok, _ in t.seen}


def nav(t, headers):
    t.HDRLOG, t.seen = headers, []
    t.nav_headers_checks()
    return show(f"nav_headers_checks on {headers}", t, ("nav headers: open", "nav headers: link", NEW_NAV))


def settle(t, probe, entries):
    queue = entries[:12]

    def abx(*a, **kw):
        argv, code, secs, t0, out = queue.pop(0)
        assert argv.split()[0] == a[0], (argv, a)
        return t.R(a, code, out, "", t0, t0 + secs)
    t.abx, t.LOG, t.seen = abx, probe, []
    t.check_type_settle()
    return show(f"check_type_settle on {probe}", t, ("type --settle",))


def main():
    out = OUT
    t = load(out / "it")
    entries = transcript(RUN_DIR / "transcript.txt")
    start = next(i for i, e in enumerate(entries) if e[0].startswith("open ") and e[0].endswith("tag=settle0"))
    entries = entries[start:start + 12]
    print("replayed commands: " + "; ".join(f"{e[0]} [exit {e[1]}]" for e in entries))
    print(f"recorded run: {RUN_DIR}")
    print(f"harness: {HARNESS}")

    recorded_nav = nav(t, RUN_DIR / "headers.jsonl")
    broken_headers = out / "headers-open-as-page-navigation.jsonl"
    with (RUN_DIR / "headers.jsonl").open() as src, broken_headers.open("w") as dst:
        for line in src:
            rec = json.loads(line)
            if rec.get("path") == "/index.html?tag=stale":
                rec["headers"] = [[k, "same-origin" if k == "Sec-Fetch-Site" else v] for k, v in rec["headers"]]
                rec["headers"].append(["Referer", "http://127.0.0.1:8771/page2.html?tag=p2"])
            dst.write(json.dumps(rec) + "\n")
    broken_nav = nav(t, broken_headers)

    recorded_settle = settle(t, RUN_DIR / "probe-abx.jsonl", entries)
    settle1 = entries[6]
    assert settle1[0].startswith("type ") and settle1[0].endswith("--settle"), settle1
    t1_ms = (settle1[3] + settle1[2]) * 1000
    rows = [json.loads(line) for line in (RUN_DIR / "probe-abx.jsonl").read_text().splitlines() if '"settle1"' in line]
    load_rows = sorted((r for r in rows if r.get("tag") == "settle1" and "pid" in r), key=lambda r: r["wall"])
    last_key = max(k["wall"] for r in load_rows for k in r["x"]["keys"])
    first_after = next(r for r in load_rows if r["wall"] >= last_key)
    moved = copy.deepcopy(first_after)
    moved["wall"] = min(first_after["wall"] + 400, t1_ms)
    moved["x"]["mmEv"] += 5
    moved["x"]["wheels"] += 1
    broken_probe = out / "probe-moves-during-settle.jsonl"
    broken_probe.write_text((RUN_DIR / "probe-abx.jsonl").read_text() + json.dumps(moved) + "\n")
    print(f"settle1: last key at wall {last_key}, first line after it at {first_after['wall']}, type ended at "
          f"{t1_ms:.0f}; added line at {moved['wall']} with mmEv {first_after['x']['mmEv']}->{moved['x']['mmEv']}, "
          f"wheels {first_after['x']['wheels']}->{moved['x']['wheels']}")
    broken_settle = settle(t, broken_probe, entries)

    new_nav = next(n for n in recorded_nav if n.startswith(NEW_NAV))
    new_settle = next(n for n in recorded_settle if n.startswith(NEW_SETTLE))
    ok = (all(recorded_nav.values()) and not broken_nav[new_nav]
          and all(v for n, v in broken_nav.items() if n != new_nav)
          and all(recorded_settle.values()) and not broken_settle[new_settle]
          and all(v for n, v in broken_settle.items() if n != new_settle))
    print("RESULT: " + ("each new check passes on the recorded run and alone fails on its broken copy" if ok
                        else "UNEXPECTED: see the lines above"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
