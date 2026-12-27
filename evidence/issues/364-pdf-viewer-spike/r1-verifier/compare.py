"""Verifier r1 (#364): main-vs-branch comparison of the same spike run. Normalizes ports, ids, refs, paths and times,
then diffs transcript.txt and each <leg>-raw.txt. Run: python3 -I compare.py <main dir> <branch dir>."""
import difflib, re, sys
from pathlib import Path
main, branch = Path(sys.argv[1]), Path(sys.argv[2])
def norm(s):
    s = re.sub(r"127\.0\.0\.1:\d+", "127.0.0.1:PORT", s)
    s = re.sub(r"\b[0-9A-F]{32}\b", "ID", s)
    s = re.sub(r"\[(f\d+)?e\d+\]", "[REF]", s)
    s = re.sub(r"\b(e|f1e)\d+\b", "REF", s)
    s = re.sub(r"/\S*/(main-run|branch-run)/", "/OUT/", s)
    s = re.sub(r"/var/folders/\S+", "TMP", s)
    s = re.sub(r"chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/[0-9a-f-]{36}", "chrome-extension://VIEWER/UUID", s)
    lines = s.splitlines()  # Target.getTargets order varies run to run: compare the target lines as a sorted block
    return [l for l in lines if not l.startswith("target:")] + sorted(l for l in lines if l.startswith("target:"))
rc = 0
for name in ("transcript.txt", "same-tab-raw.txt", "new-tab-raw.txt"):
    a, b = norm((main / name).read_text()), norm((branch / name).read_text())
    d = list(difflib.unified_diff(a, b, f"main/{name}", f"branch/{name}", lineterm="", n=0))
    # target listings include Chrome's own browser_ui / service_worker / background_page targets, whose count varies
    d = [l for l in d if not re.match(r"^[-+]target: type=(browser_ui|service_worker|background_page|other)", l)]
    real = [l for l in d if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    print(f"== {name}: {len(a)} vs {len(b)} lines, {len(real)} differing lines after normalizing")
    print("\n".join(real))
    rc |= bool(real)
sys.exit(rc)
