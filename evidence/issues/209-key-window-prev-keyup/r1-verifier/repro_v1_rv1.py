"""#209 live reproduction: the #164 type checks 112-114 (V1 icon, V1 focusable icon, RV1 combobox) repeated N times
in a throwaway Chrome on the local probe page, each command judged by BOTH harnesses on the same probe log.

The branch's stealth-check/t_abx.py is imported as a module and drives everything with its own abx(), ref(),
page_line(), wait_for() and check predicates (lines 2601-2616). Main's t_abx.py (argv[1], an exported copy) is
imported too, pointed at the same probe log, and judges the same R objects with its own keys_in/clicks_in.
Per command it also prints the gap from the previous command's last key (page Date.now()) to this command's t0:
the issue says main fails exactly when that gap is under 300 ms.

Run from the worktree root (lane A2 ad hoc ports: CDP 9351, web 8880-8886):
  uv run --project abx python <this file> <main t_abx.py> <scratch dir> [repeats]"""
import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

MAIN_PATH, SCRATCH, N = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 10
BRANCH_PATH = Path.cwd() / "stealth-check" / "t_abx.py"
os.environ.update(ABX_IT_CDP_PORT="9351", ABX_IT_WEB_PORT="8880", ABX_IT_BASE=str(SCRATCH))


def load(label, path):
    sys.argv = [str(path)]
    spec = importlib.util.spec_from_file_location(f"t_abx_{label}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b = load("branch", BRANCH_PATH)
m = load("main", MAIN_PATH)
m.LOG = b.LOG
assert b.CDP_PORT == 9351 and b.WEB_PORT == 8880 and not b.port_open(9351) and not b.port_open(8880)
print(f"branch harness {BRANCH_PATH}\nmain harness   {MAIN_PATH}\nprobe log      {b.LOG}\n", flush=True)


def judge(mod, r, field, click_el):
    """The check predicate of t_abx.py 2601-2616, minus exit/typed (shared, printed separately)."""
    ks = mod.keys_in(r)
    ok = bool(ks) and all(k["el"] == field for k in ks)
    if click_el:
        ok = ok and len([c for c in mod.clicks_in(r) if c["el"] == click_el]) == 1
    return ok, [(k["ty"], k["key"], k["el"]) for k in ks][:4]


def last_key_wall_before(r):
    walls = [k["wall"] for l in b.latest_per_page() for k in l["x"]["keys"] if k["wall"] < r.t0 * 1000]
    return max(walls) if walls else None


srv = subprocess.Popen([sys.executable, str(b.SC / "server.py"), str(b.SC / "www"), str(b.LOG), str(b.WEB_PORT),
                        str(b.HDRLOG)])
tally = {}
try:
    time.sleep(1)
    for i in range(N):
        load_avg = subprocess.run(["sysctl", "-n", "vm.loadavg"], capture_output=True, text=True).stdout.strip()
        print(f"--- repeat {i + 1} of {N}; load {load_avg}", flush=True)
        o = b.abx("open", b.BASE + "/index.html?tag=it")
        s = b.abx("snapshot")
        steps = [("112", "Late icon", "button", "late", "latefield", None, "late"),
                 ("113", "Late tab icon", "button", "late", "latefield2", None, "late"),
                 ("114", "Fruit picker", "combobox", "b", "fruitbtn", "fruitbtn", "Banana")]
        for num, name, role, text, field, click_el, want in steps:
            r = b.abx("type", b.ref(s.out, role, name) or "e0", text)
            fld = "fruitpick" if num == "114" else field
            typed = b.wait_for(lambda: (b.page_line("index.html", "it") or {"fields": {}})["fields"].get(fld) == want)
            prev = last_key_wall_before(r)
            gap = None if prev is None else round(r.t0 * 1000 - prev)
            (okb, kb), (okm, km) = judge(b, r, field, click_el), judge(m, r, field, click_el)
            vb = "PASS" if r.code == 0 and typed and okb else "FAIL"
            vm = "PASS" if r.code == 0 and typed and okm else "FAIL"
            tally.setdefault((num, vm, vb), 0)
            tally[(num, vm, vb)] += 1
            own = [k["wall"] for k in b.keys_in(r)]
            first = round(min(own) - r.t0 * 1000) if own else None
            print(f"check {num}: exit={r.code} typed={bool(typed)} gap_prev_key_to_t0={gap} ms "
                  f"first_own_key_after_t0={first} ms  "
                  f"main {vm} keys[:4]={km}  branch {vb} keys[:4]={kb}", flush=True)
    print("\ntally (check, main, branch): count")
    for k in sorted(tally):
        print(f"  {k}: {tally[k]}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={b.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={b.PROFILE}"], capture_output=True)
