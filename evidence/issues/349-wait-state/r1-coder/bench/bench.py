"""Ad hoc bench (TELLS B14, #349): main-thread gaps a 16 000-element page logs while `abx wait --ref <Continue> --state
enabled --timeout 12` waits on a button that never enables, against `abx wait --text "<never>" --timeout 12` on the
same page (no frame, so no AX read). Each trial is a fresh load. Uses the throwaway Chrome abx launches on $ABX_PORT
and a plain http.server on $BENCH_PORT serving big.html. Prints one JSON line per trial and a summary."""
import json
import re
import subprocess
import sys
import time

ROOT, BASE, TRIALS = sys.argv[1], sys.argv[2], int(sys.argv[3])


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", f"{ROOT}/abx", "abx", *a], capture_output=True, text=True)
    return p, t0, time.time()


def gaps():
    p, _, _ = abx("text")
    m = re.search(r"gaps (\[.*?\]\])|gaps \[\]", p.stdout)
    return json.loads(m.group(1)) if m and m.group(1) else []


rows = []
for i in range(TRIALS):
    for kind in ("ref", "text"):
        abx("open", f"{BASE}/big.html?t={kind}{i}")
        snap, _, _ = abx("snapshot", "--find", "Continue")
        ref = re.search(r'button "Continue" \(disabled\) \[(e\d+)\]', snap.stdout).group(1)
        time.sleep(1.0)
        argv = ("wait", "--ref", ref, "--state", "enabled", "--timeout", "12") if kind == "ref" else \
            ("wait", "--text", "never on this page", "--timeout", "12")
        w, t0, t1 = abx(*argv)
        time.sleep(1.5)  # the page's own 250 ms display timer runs about once a second while hidden
        inside = [g for g in gaps() if t0 * 1000 <= g[0] <= t1 * 1000 + 300]
        row = {"trial": i, "kind": kind, "exit": w.returncode, "line1": w.stdout.splitlines()[0][:90],
               "wait_s": round(t1 - t0, 2), "gaps": len(inside), "stalled_ms": sum(g[1] for g in inside),
               "gap_ms": [g[1] for g in inside]}
        row["stalled_share"] = round(row["stalled_ms"] / 1000 / row["wait_s"], 3)
        rows.append(row)
        print(json.dumps(row), flush=True)
for kind in ("ref", "text"):
    rs = [r for r in rows if r["kind"] == kind]
    print(f"{kind}: stalled_share={[r['stalled_share'] for r in rs]} gaps={[r['gaps'] for r in rs]} "
          f"gap_ms={[r['gap_ms'] for r in rs]}")
