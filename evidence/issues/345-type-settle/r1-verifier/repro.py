"""#345 verifier r1: main vs branch on typesettle.html, written independently of the coder's measure.py.

uv run --project abx python evidence/issues/345-type-settle/r1-verifier/repro.py <main abx project> <branch abx project> \
    <out dir> [--runs 5]

One throwaway Chrome on CDP 9341 (scratch profile, ABX_PACE=0), stealth-check/www served on 127.0.0.1:8781 with the
probe log. Per run, alternating which version goes first, each on a fresh load of typesettle.html:
  main-type      main's `type <combobox> "San F"`, `snapshot` at once, then `snapshot` again 1.5 s later
  branch-settle  the branch's `type <combobox> "San F" --settle`, `snapshot` at once; then on the same page
                 `type <combobox> "San Fr" --clear --settle`, `snapshot` at once (only San Francisco should be listed)
  branch-plain   the branch's `type <combobox> "San F"` (no flag), `snapshot` at once, `snapshot` 1.5 s later: plain
                 `type` must behave as main's
For each `type` the probe log gives: the character keydowns and mousedowns inside the command's window, every
timestamped page event (key, click, input, focus/blur, pointer leave) after the last keyup and before the command
ended, the change in mousemove/wheel/scroll counts from the first probe row after the last keyup to the final row,
and the probe's B3 foreign-caller count and untrusted-input flag.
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

ROOT = Path(__file__).resolve().parents[4]
ap = argparse.ArgumentParser()
ap.add_argument("main")
ap.add_argument("branch")
ap.add_argument("out")
ap.add_argument("--runs", type=int, default=5)
args = ap.parse_args()

CDP, WEB = 9341, 8781
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.gettempdir()) / "abx-345-verify" / time.strftime("run-%Y%m%d-%H%M%S")
PROFILE, HOME, LOG = RUN / "profile", RUN / "home", RUN / "probe.jsonl"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0")
PROJ = {"main": Path(args.main).resolve(), "branch": Path(args.branch).resolve()}
PLACES = ["San Francisco, CA", "San Fernando, CA", "San Felipe, Baja California"]
OUT = Path(args.out)
OUT.mkdir(parents=True, exist_ok=True)
transcript = (OUT / "transcript.txt").open("w")


def abx(version, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(PROJ[version]), "abx", *a], env=dict(ENV, ABX_AGENT=version),
                       capture_output=True, text=True, timeout=120)
    t1 = time.time()
    transcript.write(f"[{version} {t0:.3f}-{t1:.3f} {t1 - t0:.2f}s] $ abx {' '.join(a)}\nexit {p.returncode}\n"
                     f"{p.stdout}{p.stderr}\n")
    transcript.flush()
    return {"argv": list(a), "code": p.returncode, "out": p.stdout, "err": p.stderr, "t0": t0, "t1": t1}


def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}".*\[(e\d+)\]', out, re.M)
    return m.group(1) if m else "e0"


def options(out):
    return [m.group(1) for m in re.finditer(r'^\s*- option "([^"]*)"', out, re.M)]


def probe(tag):
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip()]
    return sorted((r for r in rows if r.get("tag") == tag), key=lambda r: r["wall"])


def page_input(tag, t):
    """What the page saw during the `type` command t."""
    rows = probe(tag)
    x = rows[-1]["x"]
    t0, t1 = t["t0"] * 1000, t["t1"] * 1000
    keys = [k for k in x["keys"] if t0 <= k["wall"] <= t1]
    last_up = max((k["wall"] for k in keys if k["ty"] == "u"), default=t0)
    timed = {"keys": x["keys"], "clicks": x["clicks"], "inputEv": x["inputEv"], "focusLog": x["focusLog"],
             "leaves": x.get("leaves", [])}
    after = {n: [e for e in evs if last_up < e["wall"] <= t1] for n, evs in timed.items()}
    first_after = next((r for r in rows if r["wall"] >= last_up), rows[-1])["x"]
    at_end = [r for r in rows if r["wall"] <= t1 + 200][-1]  # the probe posts 150 ms after a change
    return {"keydowns": "".join(k["key"] for k in keys if k["ty"] == "d" and len(k["key"]) == 1),
            "keydowns_all": [k["key"] for k in keys if k["ty"] == "d"],
            "mousedowns": len([c for c in x["clicks"] if t0 <= c["wall"] <= t1]),
            "settle_window_ms": round(t1 - last_up),
            "focuslog_ms_before_end": [(e["ty"], round(t1 - e["wall"])) for e in x["focusLog"] if last_up < e["wall"] <= t1],
            "events_after_last_keyup": {n: v for n, v in after.items() if v},
            "counts_change_after_last_keyup": {k: at_end["x"][k] - first_after[k] for k in ("mmEv", "wheels", "scrolls")},
            "b3_foreign": rows[-1]["b3"]["foreign"],
            "untrusted": rows[-1].get("untrustedInput"), "progFocus": x.get("progFocus")}


def fresh(version, tag):
    abx(version, "open", f"{BASE}/typesettle.html?tag={tag}")
    s = abx(version, "snapshot")
    return ref(s["out"], "combobox", "Where to?")


def scenario(name, i):
    tag = f"{name}-{i}"
    version = name.split("-")[0]
    r = fresh(version, tag)
    flags = ["--settle"] if name == "branch-settle" else []
    t = abx(version, "type", r, "San F", *flags)
    at_once = abx(version, "snapshot")
    row = {"scenario": name, "run": i, "type_exit": t["code"], "type_out": t["out"], "type_err": t["err"][-300:],
           "type_s": round(t["t1"] - t["t0"], 3), "listed_at_once": options(at_once["out"])}
    if name == "branch-settle":
        c = abx(version, "type", r, "San Fr", "--clear", "--settle")
        row["clear_exit"], row["clear_out"] = c["code"], c["out"]
        row["clear_listed_at_once"] = options(abx(version, "snapshot")["out"])
        time.sleep(0.6)
        row["clear_page"] = page_input(tag, c)
    else:
        time.sleep(1.5)
        row["listed_later"] = options(abx(version, "snapshot")["out"])
    time.sleep(0.6)
    row["page"] = page_input(tag, t)
    return row


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"),
                            str(ROOT / "stealth-check" / "www"), str(LOG), str(WEB)])
    rows = []
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/typesettle.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        order = ["main-type", "branch-settle", "branch-plain"]
        with (OUT / "rows.jsonl").open("w") as f:
            for i in range(args.runs):
                for name in (order if i % 2 == 0 else order[::-1]):
                    row = scenario(name, i)
                    rows.append(row)
                    f.write(json.dumps(row) + "\n")
                    print(json.dumps({k: row[k] for k in row if k not in ("type_out", "clear_out", "type_err")}),
                          flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        srv.terminate()
    summary(rows)


def summary(rows):
    out = [f"#345 verifier repro: {args.runs} runs per scenario; main={PROJ['main']} branch={PROJ['branch']}; "
           f"Chrome CDP {CDP}, web {WEB}; run dir {RUN}"]
    for name in ("main-type", "branch-plain", "branch-settle"):
        rs = [r for r in rows if r["scenario"] == name]
        n = len(rs)
        line = (f"{name}: type exit 0 {sum(r['type_exit'] == 0 for r in rs)}/{n}; "
                f"snapshot at once lists all 3 {sum(r['listed_at_once'] == PLACES for r in rs)}/{n}, "
                f"lists none {sum(r['listed_at_once'] == [] for r in rs)}/{n}; ")
        if name != "branch-settle":
            line += f"snapshot 1.5 s later lists all 3 {sum(r['listed_later'] == PLACES for r in rs)}/{n}; "
        else:
            line += (f"then `type \"San Fr\" --clear --settle` exit 0 {sum(r['clear_exit'] == 0 for r in rs)}/{n}, "
                     f"snapshot at once lists only San Francisco "
                     f"{sum(r['clear_listed_at_once'] == PLACES[:1] for r in rs)}/{n}; ")
        p = [r["page"] for r in rs]
        line += (f"character keydowns == 'San F' {sum(x['keydowns'] == 'San F' for x in p)}/{n}, "
                 f"one mousedown {sum(x['mousedowns'] == 1 for x in p)}/{n}, "
                 f"no key/click/input/leave event after the last keyup {sum(not (set(x['events_after_last_keyup']) - {'focusLog'}) for x in p)}/{n}, "
                 f"focus-log entries after it {sorted({e['ty'] for x in p for e in x['events_after_last_keyup'].get('focusLog', [])})}, "
                 f"no mousemove/wheel/scroll after it "
                 f"{sum(not any(x['counts_change_after_last_keyup'].values()) for x in p)}/{n}, "
                 f"B3 foreign 0 {sum(x['b3_foreign'] == 0 for x in p)}/{n}, untrusted false "
                 f"{sum(not x['untrusted'] for x in p)}/{n}; "
                 f"median type {statistics.median(r['type_s'] for r in rs):.2f}s, median last keyup to end "
                 f"{statistics.median(x['settle_window_ms'] for x in p)} ms; "
                 f"stdout lines other than url=/title=: {sorted({ln for r in rs for ln in r['type_out'].splitlines() if not ln.startswith(('url=', 'title='))})}")
        out.append(line)
    text = "\n".join(out) + "\n"
    (OUT / "summary.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
