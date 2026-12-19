"""usage: python3 -I names_reported.py <t_abx.py> <results.json>: how many ALL_CHECKS names the run reported verbatim, and which it did not."""
import ast, json, sys
tree = ast.parse(open(sys.argv[1]).read())
names = next(ast.literal_eval(n.value) for n in ast.walk(tree)
             if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ALL_CHECKS" for t in n.targets))
rows = json.load(open(sys.argv[2]))
reported = {r[1] for r in rows}
missing = [i for i, n in enumerate(names) if n not in reported]
print(f"ALL_CHECKS: {len(names)} names; reported verbatim: {len(names) - len(missing)}; missing: {missing}")
print("rows with detail 'not reported: nothing in the run checked it':", sum(1 for r in rows if r[2].startswith("not reported")))
print("statuses:", {s: sum(1 for r in rows if r[0] == s) for s in ("PASS", "FAIL", "NOT-EXERCISED", "INFO")})
