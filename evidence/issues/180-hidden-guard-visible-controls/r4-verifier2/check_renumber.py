"""Checks that merge 55aec6a6 only moved the #180 ALL_CHECKS entries: same text, new indices, main's list intact."""
import ast, re, subprocess

def show(rev):
    return subprocess.check_output(["git", "show", f"{rev}:stealth-check/t_abx.py"]).decode()

def all_checks(src):
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS":
            return [ast.literal_eval(e) for e in n.value.elts]

head, main, pre = show("HEAD"), show("origin/main"), show("fe5ffcdb")
br, mn, pr = all_checks(head), all_checks(main), all_checks(pre)
print(f"ALL_CHECKS: HEAD {len(br)}, origin/main {len(mn)}, branch before merge (fe5ffcdb) {len(pr)}")
print("origin/main's list is HEAD's first", len(mn), "entries unchanged:", br[:len(mn)] == mn)
for k in range(8):
    print(f"pre[{233 + k}] == HEAD[{309 + k}]:", pr[233 + k] == br[309 + k], "|", br[309 + k][:70])
print("HEAD[317] (new, 6ec90af9):", br[317][:100])
idx = sorted(int(i) for i in re.findall(r"ALL_CHECKS\[(\d+)\]", head[head.index("def check_hidden_guard"):].split("\ndef ")[0]))
idx += [int(i) for i in re.findall(r"\((\d+), \[", head[head.index("def check_hidden_guard"):].split("\ndef ")[0])]
print("indices check_hidden_guard uses at HEAD:", sorted(set(idx)))
