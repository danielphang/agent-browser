"""Tabulate repro-main.txt vs repro-branch.txt: per STEP, exit code, first output line, and the change in the page's
own main-world event counters (PAGE-LOG after the step minus before). usage: python3 compare.py main.txt branch.txt"""
import json, re, sys

def steps(path):
    t = open(path).read()
    logs = [json.loads(m) if m != "{}" else {} for m in
            (re.sub(r"^EV (\{.*?\}).*$", r"\1", l) if l.startswith("EV") else "{}"
             for l in re.findall(r"^PAGE-LOG: (.*?) \| FRAME-LOG", t, re.M))]
    flogs = re.findall(r"\| FRAME-LOG: (.*?) $", t, re.M)
    out = []
    for i, m in enumerate(re.finditer(r"^STEP (\S+) (\S+).*\n\$ abx .*\n\[exit (\d+)\]\n(.*)\n", t, re.M)):
        before, after = logs[i], logs[i + 1]
        d = {k: after.get(k, 0) - before.get(k, 0) for k in after if after.get(k, 0) != before.get(k, 0)}
        fd = "" if flogs[i] == flogs[i + 1] else f" frame {flogs[i]} -> {flogs[i + 1]}"
        out.append((m[1], m[2], m[3], m[4], (json.dumps(d) if d else "none") + fd))
    return out

desc = ["disabled button (span child)", "disabled checkbox in <label>", "button in disabled fieldset",
        "button in first <legend> of disabled fieldset (enabled)", "aria-disabled button (enabled)",
        "disabled option in listbox", "option in disabled optgroup", "enabled option", "disabled <select>",
        "disabled text field", "disabled file input", "disabled fieldset in iframe", "disabled button below the fold",
        "hover disabled button"]
a, b = steps(sys.argv[1]), steps(sys.argv[2])
print("| # | case | cmd | main exit / line | main page events | branch exit / line | branch page events |")
print("|---|---|---|---|---|---|---|")
for i, (x, y) in enumerate(zip(a, b)):
    print(f"| {i+1} | {desc[i]} | {x[0]} | {x[2]} `{x[3][:60]}` | {x[4]} | {y[2]} `{y[3][:60]}` | {y[4]} |")
print(f"\nsteps parsed: main {len(a)}, branch {len(b)}")
