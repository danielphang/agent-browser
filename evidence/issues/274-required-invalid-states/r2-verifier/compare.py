"""r2 verifier for #274: main vs branch on the same repro. Refs (eNN) are per-run Chrome ids, so they are masked.
Pass when: (1) the branch output equals main's once `required`/`invalid` are removed from each state list;
(2) main never prints a state the branch line lacks; (3) the Done-when lines hold on the branch after the refused
submit; (4) the spelling page prints what DESIGN-abx.md now says (V1)."""
import re, sys

UV_NOISE = re.compile(r"^(--- stderr|Using CPython .*|Creating virtual environment at: .*|\s+(Building|Built) abx @ .*|Installed \d+ packages in .*)$")
noise = {}

def body(path):
    """Drop the two header lines and uv's one-time venv build on stderr (the main copy is a fresh git archive, so its
    first `uv run` builds a venv); every dropped line is kept in `noise` and printed, and it must be only that."""
    lines = open(path).read().splitlines()[2:]
    noise[path] = [l for l in lines if UV_NOISE.match(l)]
    return [re.sub(r"\[(f\d+)?e\d+\]", "[e#]", l) for l in lines if not UV_NOISE.match(l)]

def strip_new(l):
    m = re.search(r" \(([a-z, ]+)\) \[", l)
    if not m: return l
    kept = [s for s in m[1].split(", ") if s not in ("required", "invalid")]
    return l[:m.start()] + (f" ({', '.join(kept)})" if kept else "") + l[m.end() - 2:]

main, branch = body(sys.argv[1]), body(sys.argv[2])
ok = True
def check(name, cond, detail=""):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name + (f"  {detail}" if detail else ""))

for p, n in noise.items(): print(f"dropped from {p} (uv venv build, not abx output): {n}")
check("no other stderr in either run", all("--- stderr" not in l for l in main + branch))

check("same line count", len(main) == len(branch), f"main {len(main)} branch {len(branch)}")
diffs = [(i, m, b) for i, (m, b) in enumerate(zip(main, branch)) if m != b]
bad = [(i, m, b) for i, m, b in diffs if strip_new(b) != m]
check("branch == main after removing required/invalid", not bad, f"{len(diffs)} lines differ, all only by the new words" if not bad else repr(bad[:3]))
for i, m, b in diffs: print(f"    main  : {m}\n    branch: {b}")
lost = [m for m, b in zip(main, branch) if re.search(r" \([a-z, ]+\) \[", m) and set(re.search(r"\(([a-z, ]+)\) \[", m)[1].split(", ")) - set((re.search(r"\(([a-z, ]+)\) \[", b) or [None, ""])[1].split(", "))]
check("main prints no state the branch lacks", not lost, repr(lost))

text = "\n".join(branch)
sections = text.split("===== ")
req = next(s for s in sections if s.startswith("required.html"))
after = req.split("$ abx click")[1]
check("click on Book: exit 0 ok, url unchanged", re.search(r"\[exit 0\]\nok\nurl=http://127.0.0.1:8811/required.html ", after) is not None)
snap = after.split("$ abx snapshot")[1]
for want in ['- textbox "Name" (required, focused) [e#]', '- textbox "Email" = "abc" (required, invalid) [e#]',
             '- textbox "Phone" [e#]', '- checkbox "I agree" (invalid) [e#]']:
    check(f"after the refused submit, branch prints {want}", want in snap.splitlines())
sp = next(s for s in sections if s.startswith("spelling.html"))
for want in ['- textbox "Plain" = "ok" [e#]', '- textbox "False" = "ok" [e#]', '- textbox "Spelling" = "teh" (invalid) [e#]',
             '- textbox "Grammar" = "he go" (invalid) [e#]']:
    check(f"V1 spelling page on branch: {want}", want in sp.splitlines())
print("RESULT", "pass" if ok else "fail")
sys.exit(0 if ok else 1)
