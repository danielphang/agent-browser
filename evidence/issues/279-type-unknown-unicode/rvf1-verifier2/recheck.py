"""Re-check RV2-1 and RV2-2 (r1-review2) at a given commit, independent of the coder's script.

Usage: python3 recheck.py <worktree root> <commit> <live PR body file>
Reads files from git at <commit> (not the working tree). Prints each stale line the reviewer quoted,
then whether it is still there, and whether each new claim points at a raw line that says it.
Exit 0 when neither finding reproduces and every new pointer holds.
"""
import ast
import re
import subprocess
import sys
from pathlib import Path

root, commit, pr_body = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
EV = "evidence/issues/279-type-unknown-unicode"
RAW = root.parent.parent / "agent-browser-evidence" / "issues/279-type-unknown-unicode"
bad = 0


def at(path):
    return subprocess.run(["git", "-C", str(root), "show", f"{commit}:{path}"],
                          capture_output=True, text=True, check=True).stdout


def show(label, ok, detail=""):
    global bad
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label}{': ' + detail if detail else ''}")


def sec_end(text, start):
    end = text.find("\n## ", start + 1)
    return len(text) if end < 0 else end


def flat(text):
    return " ".join(text.split())


print(f"# commit {subprocess.run(['git', '-C', str(root), 'rev-parse', commit], capture_output=True, text=True).stdout.strip()}")
report = at(f"{EV}/REPORT.md")
prose, _, tables = report.partition("\n## Checks\n")
body = pr_body.read_text()

print("\n# RV2-1: the stale sentences r1-review2/stale-docs.txt quoted (REPORT.md 78, 89-91; PR body 34-36)")
STALE = [
    ("REPORT.md", prose, "left to that round's verifier"),
    ("REPORT.md", prose, "the loop 6 coder did not run it"),
    ("REPORT.md", prose, "The two test changes wait for the verifier's ruling"),
    ("REPORT.md", prose, "wait for that round's verifier to rule"),
    ("PR body", body, "wait for the verifier's ruling"),
    ("PR body", body, "left to the verifier"),
]
for where, text, phrase in STALE:
    show(f"{where} no longer says {phrase!r}", phrase.lower() not in flat(text).lower())
# any other pending-wording in the prose or body
PENDING = re.compile(r"\b(wait|waits|waiting|pending|left to)\b[^.]{0,60}\b(verifier|ruling)", re.I)
for where, text in (("REPORT.md prose", prose), ("PR body", body)):
    hits = [m.group(0) for m in PENDING.finditer(flat(text))]
    show(f"{where} has no other pending-ruling wording", not hits, "; ".join(hits))
show("REPORT.md has an r4-verifier checks table", "\n### r4-verifier — " in tables
     and "| main-vs-branch regression run" in tables.split("### r4-verifier — ", 1)[1].split("\n### ", 1)[0])
show("REPORT.md prose cites r4-verifier/main-vs-branch.txt", "r4-verifier/main-vs-branch.txt" in prose)
show("PR body states the post-merge main run (302 PASS) and the ruling",
     "302 PASS" in body and "ruled accepted" in body)
body_lines = body.split("---\n", 1)[-1].rstrip("\n").splitlines()
show("PR body (from 'Closes #279' to the end) is at most 40 lines", len(body_lines) <= 40, str(len(body_lines)))

print("\n# RV2-1: each new pointer says what the prose claims")
mvb = at(f"{EV}/r4-verifier/main-vs-branch.txt")
for line in ("main: ['SUMMARY: 302 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0', 'exit=0', 'elapsed_s=2558']",
             "branch: ['SUMMARY: 303 PASS, 0 FAIL, 20 not exercised, 1556 INFO; exit 0', 'exit=0', 'elapsed_s=2566']",
             "only on main: {}", "status differs (main -> branch): {}", "PASS on main, not all PASS on branch: []"):
    show(f"REPORT.md quote is in r4-verifier/main-vs-branch.txt: {line[:50]}...", line in mvb and line in prose)
rm = at(f"{EV}/r4-verifier/repro-main.txt")
show("r4-verifier/repro-main.txt: main's abx type exits 2 and types nothing",
     "not a single printable character\nexit=2" in rm and "typebox = ''" in rm)
full = (RAW / "r4-verifier/integration-branch.txt").read_text().splitlines()
show("line 21 of the raw r4-verifier/integration-branch.txt is the #279 PASS line",
     full[20].startswith("PASS type: emoji and symbols newer than Python's Unicode tables") and "(#279)" in full[20],
     full[20][:90])
dec = at("DECISIONS.md")
r4 = dec.index("## Test-change ruling: the type-unicode check passes its name as text")
show("DECISIONS.md holds r4-verifier's ruling, accepted",
     "ruled **accepted**" in dec[r4:sec_end(dec, r4)], f"line {dec[:r4].count(chr(10)) + 1}")

print("\n# RV2-2: the #279 decision names its check; that name is the one t_abx.py passes and reports")
start = dec.index("## `abx type` refuses by Unicode category")
section = dec[start:sec_end(dec, start)]
show("the #279 decision has no 'check 186' pointer", "check 186" not in section)
tabx = at("stealth-check/t_abx.py")
names = next(ast.literal_eval(n.value) for n in ast.walk(ast.parse(tabx))
             if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ALL_CHECKS" for t in n.targets))
i279 = [i for i, n in enumerate(names) if "(#279)" in n]
print(f"len(ALL_CHECKS)={len(names)} ALL_CHECKS[186]={names[186][:70]!r} #279 index={i279}")
show("exactly one ALL_CHECKS name carries (#279)", len(i279) == 1)
name = names[i279[0]]
show("the decision quotes that name exactly", name in flat(section), name)
show("the raw integration run reports that name, PASS", any(l.startswith(f"PASS {name} ") for l in full))
# any other '186' left in #279 decisions that still points at the wrong check
for m in re.finditer(r"^## .*#279.*$", dec, re.M):
    sec = dec[m.start():sec_end(dec, m.start())]
    for i, l in enumerate(sec.splitlines()):
        if "186" in l and "ALL_CHECKS[186]" not in l:
            print(f"  note: '186' in '{m.group(0)[:60]}...': {l.strip()[:110]}")
print(f"\nexit={1 if bad else 0}")
sys.exit(1 if bad else 0)
