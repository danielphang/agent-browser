"""Check the merge of main into the #165 branch for t_abx.py: the branch's added lines survive with only the
ALL_CHECKS indices 250-266 moved to 254-270, the branch's 17 check names follow main's list unchanged, and main's
list is a prefix of the merged one. Usage: renumber_check.py <branch-before-merge> <main> [<merged-rev or WORKTREE>]."""
import ast
import re
import subprocess
import sys

branch, main, merged = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "WORKTREE")
P = "stealth-check/t_abx.py"


def show(rev):
    if rev == "WORKTREE":
        return open(P).read()
    return subprocess.run(["git", "show", f"{rev}:{P}"], capture_output=True, text=True, check=True).stdout


def checks(src):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "ALL_CHECKS":
            return ast.literal_eval(node.value)


base = subprocess.run(["git", "merge-base", branch, main], capture_output=True, text=True, check=True).stdout.strip()
diff = subprocess.run(["git", "diff", "-U0", base, branch, "--", P], capture_output=True, text=True, check=True).stdout
added = [l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")]
bump = lambda l: re.sub(r"ALL_CHECKS\[(25\d|26[0-6])\]", lambda m: f"ALL_CHECKS[{int(m.group(1)) + 4}]", l)
mapped = [bump(l) for l in added]
merged_src = show(merged)
merged_lines = set(merged_src.splitlines())
missing = [l for l in mapped if l not in merged_lines]
b, m, h = checks(show(branch)), checks(show(main)), checks(merged_src)
print(f"merge-base of {branch} and {main}: {base}")
print(f"t_abx.py lines the branch added before this merge (git diff {base[:8]} {branch}): {len(added)}")
print(f"of them renumbered (ALL_CHECKS[250-266] -> [254-270]): {sum(a != b_ for a, b_ in zip(added, mapped))}")
print(f"of them not found verbatim in {merged} after that mapping: {len(missing)}")
for l in missing:
    print("  MISSING:", l)
print(f"ALL_CHECKS: branch has {len(b)}, main has {len(m)}, merged has {len(h)}")
print(f"main == merged[:{len(m)}]: {m == h[:len(m)]}")
print(f"branch[250:267] == merged[254:271]: {b[250:267] == h[254:271]}")
print(f"branch[:250] == main[:250]: {b[:250] == m[:250]}")
print(f"len(merged) == len(main) + 17: {len(h) == len(m) + 17}")
