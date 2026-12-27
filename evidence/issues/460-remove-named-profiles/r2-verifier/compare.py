"""Per case of repro.txt: exit code and stdout/stderr lines of [main] against [branch], plus the time difference.

    python3 compare.py repro.txt
"""
import re
import sys

text = open(sys.argv[1]).read()
runs = {}
for build, case, body in re.findall(r"^\[(main|branch)\] (.+?)\n(.*?)(?=^\[(?:main|branch)\] |^after cleanup)", text,
                                    re.S | re.M):
    secs = float(re.search(r"seconds=([\d.]+)", body).group(1))
    lines = [re.sub(r" seconds=[\d.]+", "", ln.strip()) for ln in body.splitlines()
             if ln.strip().startswith(("exit=", "stdout:", "stderr:", "audit hook"))]
    runs.setdefault(case, {})[build] = (lines, secs)
for case, r in runs.items():
    (m, ms), (b, bs) = r["main"], r["branch"]
    print(f"{case}: {'same' if m == b else 'DIFFERS'}; branch {bs - ms:+.2f} s")
    if m != b:
        for i in range(max(len(m), len(b))):
            a, c = (m[i] if i < len(m) else "<none>"), (b[i] if i < len(b) else "<none>")
            if a != c:
                print(f"    main:   {a}\n    branch: {c}")
