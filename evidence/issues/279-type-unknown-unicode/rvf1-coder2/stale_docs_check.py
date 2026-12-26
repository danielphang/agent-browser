"""Re-run r1-review2's stale-doc reproduction (RV2-1, RV2-2) on the fixed tree.

Usage: python3 stale_docs_check.py <worktree root> <PR body file>
Exit 0 when neither finding reproduces.
"""
import ast
import re
import sys
from pathlib import Path

root, pr_body = Path(sys.argv[1]), Path(sys.argv[2])
report = root / "evidence/issues/279-type-unknown-unicode/REPORT.md"
PENDING = re.compile(r"wait(s)? for (the|that round's|this round's) verifier|left to (the|that round's) verifier|"
                     r"loop 6 coder did not run")
bad = 0


def show(label, ok, detail=""):
    global bad
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {label}{': ' + detail if detail else ''}")


print("# RV2-1: REPORT.md prose (above '## Checks') and the PR body no longer say the loop 6 rulings or the")
print("# main-vs-branch run after the merge are pending; REPORT.md has an r4-verifier checks table")
def pending(text):
    return [m.group(0) for m in PENDING.finditer(" ".join(text.split()))]


text = report.read_text()
prose, _, tables = text.partition("\n## Checks\n")
hits = pending(prose)
show("REPORT.md prose has no pending-ruling or left-to-verifier phrase", not hits, "; ".join(hits))
show("REPORT.md has an r4-verifier checks section", "\n### r4-verifier — " in tables)
show("REPORT.md cites r4-verifier/main-vs-branch.txt in its prose", "r4-verifier/main-vs-branch.txt" in prose)
body = pr_body.read_text()
hits = pending(body)
show("PR body has no pending-ruling or left-to-verifier phrase", not hits, "; ".join(hits))
show("PR body has at most 40 lines", len(body.rstrip("\n").splitlines()) <= 40,
     str(len(body.rstrip("\n").splitlines())))

print("# RV2-2: the #279 decision in DECISIONS.md names its t_abx.py check instead of pointing at index 186")
tree = ast.parse((root / "stealth-check/t_abx.py").read_text())
names = next(ast.literal_eval(n.value) for n in ast.walk(tree)
             if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ALL_CHECKS" for t in n.targets))
i279 = [i for i, n in enumerate(names) if n.endswith("(#279)")]
print(f"len(ALL_CHECKS)={len(names)} ALL_CHECKS[186]={names[186][:60]!r}... index of #279 name={i279}")
decisions = (root / "DECISIONS.md").read_text()
start = decisions.index("## `abx type` refuses by Unicode category")
section = decisions[start:decisions.index("\n## ", start + 1)]
flat = " ".join(section.split())
show("the #279 decision has no 'check 186' pointer", "check 186" not in section)
show("the #279 decision quotes the #279 check's name exactly", len(i279) == 1 and names[i279[0]] in flat,
     names[i279[0]] if i279 else "no #279 name")
print(f"exit={1 if bad else 0}")
sys.exit(1 if bad else 0)
