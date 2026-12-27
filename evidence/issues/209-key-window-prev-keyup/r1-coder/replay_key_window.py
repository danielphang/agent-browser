"""#209: replay recorded t_abx.py runs through two copies of the harness and compare what each counts as a command's
keys and clicks.

Usage, from the worktree root:
  uv run --project abx python replay_key_window.py main=<t_abx.py> branch=<t_abx.py> -- <run output .txt>...

Each run output names its `run dir:`; runs whose transcript.txt and probe.jsonl are gone are skipped. For each run:
1. The three #164 type checks (112 icon -> latefield, 113 focusable icon -> latefield2, 114 combobox -> fruitbtn): the
   recorded PASS/FAIL, and each harness's keys_in for that command with the check's key condition (some keys, all on
   the checked field; 114 also needs one click on fruitbtn).
2. Every command in the transcript: the keys and clicks the first harness counts and the second does not, the
   previous command's window each one falls in, and the earliest own event after t0 the second harness counts.
Both copies read the probe log through the first copy's latest_per_page, once per run (main and the branch share
that function).
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
from pathlib import Path

CMD = re.compile(r"^\$ abx (.*)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]", re.M)
CHECKS = [("112", "type: an icon that focuses its field 100 ms after the click", "latefield", None),
          ("113", "type: a focusable icon that focuses its field", "latefield2", None),
          ("114", "type: a <button role=combobox>", "fruitbtn", "fruitbtn")]


def load(label, path):
    os.environ["ABX_IT_BASE"] = tempfile.mkdtemp(prefix=f"replay-{label}-")
    sys.argv = [path]
    spec = importlib.util.spec_from_file_location(f"t_abx_{label}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def commands(mod, transcript):
    return [mod.R(tuple(a.split(" ")), int(c), "", "", float(t0), float(t0) + float(s))
            for a, c, s, t0 in CMD.findall(transcript)]


def key_check(mod, r, field, click_el):
    ks = mod.keys_in(r)
    ok = r.code == 0 and bool(ks) and all(k["el"] == field for k in ks)
    if click_el:
        ok = ok and len([c for c in mod.clicks_in(r) if c["el"] == click_el]) == 1
    return ("PASS" if ok else "FAIL"), [(k["ty"], k["key"], k["el"]) for k in ks][:4]


def ident(e):
    return json.dumps(e, sort_keys=True)


def main():
    argv = sys.argv[:]
    split = argv.index("--")
    mods = [(lab, load(lab, p)) for lab, p in (a.split("=", 1) for a in argv[1:split])]
    outputs = argv[split + 1:]
    (la, ma), (lb, mb) = mods
    read_pages = ma.latest_per_page
    seen, tally, dropped_all, margins = set(), {}, [], []
    print(f"harnesses: {la} vs {lb}\n")
    print("## 1. The #164 type checks, recorded result and each harness's replay")
    for out in outputs:
        text = Path(out).read_text(errors="replace")
        m = re.search(r"^run dir: (\S+)", text, re.M)
        run = Path(m.group(1)) if m else None
        if not run or run in seen or not (run / "probe.jsonl").exists() or not (run / "transcript.txt").exists():
            continue
        seen.add(run)
        cmds = commands(ma, (run / "transcript.txt").read_text(errors="replace"))
        i = next((i for i in range(len(cmds) - 2) if [c.argv[0] for c in cmds[i:i + 3]] == ["type"] * 3
                  and [c.argv[-1] for c in cmds[i:i + 3]] == ["late", "late", "b"]), None)
        ma.LOG = run / "probe.jsonl"
        pages = read_pages()
        for mod in (ma, mb):
            mod.latest_per_page = lambda p=pages: p
        if i is not None:
            print(f"\n{out}  (run dir {run.name})")
            for (num, name, field, click_el), r in zip(CHECKS, cmds[i:i + 3]):
                rec = re.search(rf"^(PASS|FAIL) {re.escape(name)}", text, re.M)
                rec = rec.group(1) if rec else "?"
                (va, ka), (vb, kb) = key_check(ma, r, field, click_el), key_check(mb, r, field, click_el)
                tally.setdefault((num, rec, va, vb), 0)
                tally[(num, rec, va, vb)] += 1
                print(f"  check {num}: recorded {rec:4}  {la} {va} keys[:4]={ka}  {lb} {vb} keys[:4]={kb}")
        for prev, r in zip([None] + cmds, cmds):
            for kind, fn in (("key", "keys_in"), ("click", "clicks_in")):
                got_a, got_b = getattr(ma, fn)(r), getattr(mb, fn)(r)
                ids_b = {ident(e) for e in got_b}
                for e in got_a:
                    if ident(e) not in ids_b:
                        in_prev = prev is not None and prev.t0 * 1000 <= e["wall"] <= prev.t1 * 1000 + 300
                        dropped_all.append((run.name, " ".join(r.argv), kind, e.get("el"), e.get("ty", ""),
                                            round(e["wall"] - r.t0 * 1000), in_prev))
                if got_b:
                    margins.append((min(e["wall"] for e in got_b) - r.t0 * 1000, run.name, " ".join(r.argv), kind))
    print(f"\nruns replayed: {len(seen)}")
    print("\ntally (check, recorded, {}, {}): count".format(la, lb))
    for k in sorted(tally):
        print(f"  {k}: {tally[k]}")
    print(f"\n## 2. Events {la} counts toward a command and {lb} does not, over every command of every run")
    print(f"{'run':22} {'command':28} {'kind':5} {'el':12} {'ty':2} {'ms_vs_t0':>8}  in previous command's window")
    for d in dropped_all:
        print(f"{d[0]:22} {d[1][:28]:28} {d[2]:5} {str(d[3])[:12]:12} {d[4]:2} {d[5]:8}  {d[6]}")
    print(f"total: {len(dropped_all)}; in the previous command's window: {sum(d[6] for d in dropped_all)}")
    margins.sort()
    print(f"\n## 3. Earliest event {lb} counts toward a command, ms after its t0 (5 smallest of {len(margins)})")
    for ms, run, argv, kind in margins[:5]:
        print(f"  {ms:8.0f} ms  {kind:5} {argv[:40]:40} {run}")


if __name__ == "__main__":
    main()
