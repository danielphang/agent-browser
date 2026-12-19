"""#345: time `abx type` with main's abx and the branch's, and read the snapshot taken at once after it.

uv run --project abx python evidence/issues/345-type-settle/r1-coder/measure/measure.py <main abx project> \
    <branch abx project> <out dir> [--runs 10] [--branch-flag=--settle]

Serves stealth-check/www on 127.0.0.1:8780; the first abx command launches a throwaway Chrome on 9340 (scratch profile,
ABX_PACE=0). Main and branch each drive their own tab (agents `main` and `branch`) in that one Chrome. Each run, per
field and per version (alternating which goes first): a fresh load of typesettle.html, `snapshot`, `type <ref> "San F"`
(timed), then `snapshot` at once. Writes rows.jsonl (every command's output) and summary.txt to <out dir>.
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
ap = argparse.ArgumentParser()
ap.add_argument("main")
ap.add_argument("branch")
ap.add_argument("out")
ap.add_argument("--runs", type=int, default=10)
ap.add_argument("--branch-flag", action="append", default=[])
args = ap.parse_args()

CDP_PORT, WEB = 9340, 8780
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.gettempdir()) / "abx-345-measure" / time.strftime("run-%Y%m%d-%H%M%S")
PROFILE, HOME, LOG = RUN / "profile", RUN / "home", RUN / "probe.jsonl"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0")
VERSIONS = {"main": (Path(args.main).resolve(), []), "branch": (Path(args.branch).resolve(), args.branch_flag)}
FIELDS = {"combobox": ("combobox", "Where to?"), "plain": ("textbox", "Notes")}
PLACES = ["San Francisco, CA", "San Fernando, CA", "San Felipe, Baja California"]
TEXT = "San F"
OUT = Path(args.out)
OUT.mkdir(parents=True, exist_ok=True)


def abx(version, *a):
    project, _ = VERSIONS[version]
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(project), "abx", *a], env=dict(ENV, ABX_AGENT=version),
                       capture_output=True, text=True, timeout=120)
    return {"argv": list(a), "code": p.returncode, "out": p.stdout, "err": p.stderr[-400:], "t0": t0,
            "t1": time.time()}


def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}".*\[(e\d+)\]', out, re.M)
    return m.group(1) if m else "e0"


def options(out):
    return [p for p in PLACES if re.search(rf'^\s*- option "{re.escape(p)}"', out, re.M)]


def duration(version):
    rows = [json.loads(ln) for f in (HOME / "runs").glob("*/actions.jsonl") for ln in f.read_text().splitlines()]
    return [r for r in rows if r["agent"] == version and r["command"] == "type"][-1]["duration_s"]


def page_input(tag, t0, t1):
    """(character keydowns, mousedowns) the page logged between t0 and t1, from its latest probe row."""
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip()]
    rows = [r for r in rows if r.get("tag") == tag]
    if not rows:
        return None, None
    x = max(rows, key=lambda r: r["wall"])["x"]
    inside = [k for k in x["keys"] if t0 * 1000 - 300 <= k["wall"] <= t1 * 1000 + 300]
    return ("".join(k["key"] for k in inside if k["ty"] == "d" and len(k["key"]) == 1),
            len([c for c in x["clicks"] if t0 * 1000 - 300 <= c["wall"] <= t1 * 1000 + 300]))


def one(version, field, i):
    tag = f"{version}-{field}-{i}"
    o = abx(version, "open", f"{BASE}/typesettle.html?tag={tag}")
    s = abx(version, "snapshot")
    t = abx(version, "type", ref(s["out"], *FIELDS[field]), TEXT, *VERSIONS[version][1])
    after = abx(version, "snapshot")
    time.sleep(0.5)
    keys, presses = page_input(tag, t["t0"], t["t1"])
    return {"version": version, "field": field, "run": i, "open": o["code"], "snapshot": s["code"],
            "type": t, "type_s": round(t["t1"] - t["t0"], 3), "duration_s": duration(version),
            "after": after, "listed": options(after["out"]), "keys": keys, "presses": presses}


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                            str(LOG), str(WEB)])
    rows = []
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/typesettle.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        with (OUT / "rows.jsonl").open("w") as f:
            for i in range(args.runs):
                for field in FIELDS:
                    for version in (("main", "branch") if i % 2 == 0 else ("branch", "main")):
                        row = one(version, field, i)
                        rows.append(row)
                        f.write(json.dumps(row) + "\n")
                        print(f"{version:6} {field:8} run {i}: type exit {row['type']['code']} {row['type_s']:.2f}s "
                              f"(abx {row['duration_s']:.2f}s) keys={row['keys']!r} presses={row['presses']} "
                              f"listed after={len(row['listed'])}", flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        srv.terminate()
    summary(rows)


def summary(rows):
    out = [f"#345 type timing: {args.runs} runs per field and version; main={VERSIONS['main'][0]} "
           f"branch={VERSIONS['branch'][0]} branch type flags={args.branch_flag}; text {TEXT!r}; run dir {RUN}"]
    for field in FIELDS:
        got = {v: [r for r in rows if r["version"] == v and r["field"] == field] for v in VERSIONS}
        line = [f"{field}:"]
        for v, rs in got.items():
            line.append(f"{v} median wall {statistics.median(r['type_s'] for r in rs):.3f}s, median abx "
                        f"{statistics.median(r['duration_s'] for r in rs):.3f}s, exit 0 {sum(r['type']['code'] == 0 for r in rs)}"
                        f"/{len(rs)}, keydowns == {TEXT!r} {sum(r['keys'] == TEXT for r in rs)}/{len(rs)}, one press "
                        f"{sum(r['presses'] == 1 for r in rs)}/{len(rs)}, snapshot after lists all 3 options "
                        f"{sum(len(r['listed']) == 3 for r in rs)}/{len(rs)}")
        wall = [statistics.median(r["type_s"] for r in got[v]) for v in VERSIONS]
        dur = [statistics.median(r["duration_s"] for r in got[v]) for v in VERSIONS]
        line.append(f"median difference (branch - main): wall {wall[1] - wall[0]:+.3f}s, abx {dur[1] - dur[0]:+.3f}s")
        out.append("\n  ".join(line))
    text = "\n".join(out) + "\n"
    (OUT / "summary.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
