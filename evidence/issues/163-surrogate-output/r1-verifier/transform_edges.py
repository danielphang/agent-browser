"""#163: the branch's print expression on lone-surrogate shapes the integration page does not make, written to a
strict UTF-8 stdout pipe (as abx's stdout is under subprocess). Each line: case, repr in, what the pipe received."""
import json
import subprocess
import sys

CASES = {
    "high surrogate (cut at end)": json.loads('"Loved the noodles \\ud83d\\u2026"'),
    "low surrogate (cut at start)": json.loads('"\\ude0b tasty"'),
    "reversed pair": json.loads('"\\ude0b\\ud83d"'),
    "valid pair from JSON": json.loads('"\\ud83d\\ude0b"'),
    "dialog line (json.dumps ensure_ascii=False, cli.py:303)": "dialog: alert " + json.dumps(json.loads('"cut \\ud83d"'), ensure_ascii=False),
    "page text that literally says \\ud83d": "literal \\ud83d",
}
CHILD = 'import sys,json; [print("\\n".join([s]).encode(errors="backslashreplace").decode()) for s in json.loads(sys.stdin.read())]'
p = subprocess.run([sys.executable, "-c", CHILD], input=json.dumps(list(CASES.values())).encode(), capture_output=True)
got = p.stdout.decode("utf-8").splitlines()
print(f"child exit={p.returncode} stdout encoding strict utf-8 pipe; stderr={p.stderr.decode()[-200:]!r}")
for (name, s), g in zip(CASES.items(), got):
    print(f"{name}: in={s!r} out={g!r}")
