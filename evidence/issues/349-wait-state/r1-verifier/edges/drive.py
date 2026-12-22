"""Verifier r1 (#349): edge cases of `abx wait --ref` on a throwaway Chrome and a local page (edges.html).
usage: drive.py <abx project dir> <out transcript> <label>
Env: ABX_PORT, ABX_PROFILE, ABX_HOME set by the caller. The page changes every control T ms after load and logs
`changed at <Date.now()>`."""
import json, os, re, subprocess, sys, time

ABX, OUT, LABEL = sys.argv[1], sys.argv[2], sys.argv[3]
BASE = os.environ["V_BASE"]
ENV = dict(os.environ, ABX_PACE="0", ABX_AGENT="v349")
rows = []


def abx(*a, timeout=60):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=timeout)
    t1 = time.time()
    with open(OUT, "a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{t1 - t0:.2f}s] [t0={t0:.3f}]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p.returncode, p.stdout, p.stderr, t0, t1


def ref(snap, role, name):
    m = re.search(rf'- {re.escape(role)} "{re.escape(name)}"[^\n]*\[(e\d+)\]', snap)
    return m and m[1]


CASES = [  # (label, role, name, wait args, expectation)
    ("checkbox checked after change", "checkbox", "Agree", ["--state", "checked"], "ok-after"),
    ("checkbox unchecked before change", "checkbox", "Agree", ["--state", "unchecked"], "ok-before"),
    ("mixed checkbox is not checked", "checkbox", "Some", ["--state", "checked", "--timeout", "2"], "timeout"),
    ("mixed checkbox is not unchecked", "checkbox", "Some", ["--state", "unchecked", "--timeout", "2"], "timeout"),
    ("details summary expanded after change", "DisclosureTriangle", "More info", ["--state", "expanded"], "ok-after"),
    ("details summary collapsed before change", "DisclosureTriangle", "More info", ["--state", "collapsed"],
     "ok-before"),
    ("aria-disabled button enabled after change", "button", "Send", ["--state", "enabled"], "ok-after"),
    ("fieldset-disabled button enabled after change", "button", "Pay now", ["--state", "enabled"], "ok-after"),
    ("select collapsed", "combobox", "Size", ["--state", "collapsed"], "ok-before"),
    ("plain button is never collapsed", "button", "Plain", ["--state", "collapsed", "--timeout", "2"], "timeout"),
    ("switch checked after change", "switch", "Wifi", ["--state", "checked"], "ok-after"),
    ("contenteditable value after change", "textbox", "Notes", ["--value", "hello"], "ok-after"),
    ("value whitespace collapse", "textbox", "Tight", ["--value", "a b"], "ok-before"),
    ("replaced node is a stale ref", "button", "Replace", ["--state", "enabled"], "stale"),
    ("empty --value", "button", "Plain", ["--value", ""], "?"),
]

for i, (label, role, name, args, expect) in enumerate(CASES):
    tag = f"{LABEL}{i}"
    abx("open", f"{BASE}/edges.html?t=3000&tag={tag}")
    snap = abx("snapshot")[1]
    r = ref(snap, role, name)
    if not r:
        rows.append({"case": label, "ref": None, "note": "no ref in snapshot"})
        continue
    code, out, err, t0, t1 = abx("wait", "--ref", r, *args)
    text = abx("text")[1]
    m = re.search(r"changed at (\d+)", text)
    at = int(m[1]) if m else None
    rows.append({"case": label, "expect": expect, "ref": r, "exit": code, "line1": (out or err).strip().splitlines()[0]
                 if (out or err).strip() else "", "start_ms_after_change": at and round(t0 * 1000 - at),
                 "end_ms_after_change": at and round(t1 * 1000 - at)})
# hidden node: the page hides Plain 4 s after load, after the snapshot took its ref
tag = f"{LABEL}hide"
abx("open", f"{BASE}/edges.html?t=600000&hide=4000&tag={tag}")
snap = abx("snapshot")[1]
r = ref(snap, "button", "Plain")
code, out, err, t0, t1 = abx("wait", "--ref", r, "--state", "disabled", "--timeout", "6")
rows.append({"case": "node hidden after snapshot", "expect": "timeout now: hidden", "ref": r, "exit": code,
             "line1": (out or err).strip().splitlines()[0] if (out or err).strip() else ""})
with open(OUT.replace(".txt", ".json"), "w") as f:
    json.dump(rows, f, indent=1)
for row in rows:
    print(json.dumps(row))
