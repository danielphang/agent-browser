"""Runs ../r3-verifier/repro_r3.py as ../c2-coder-loop6/regress_r3.py does (www-extra pages from the raw evidence
folder), with its loop over rows F..N cut to no runs, so only row M runs: a back held past the 10 s wait by a cross-site
iframe's 12 s beforeunload (bunextfr.html?bu=12000), then a slow no-store previous page.
With --lands, the row ends with `abx wait --text "Same-page link"` (text on the previous page, back.html), so the
transcript shows whether the back lands after `abx back` has returned.
Usage: python3 repro_m.py <abx project dir> <label> <out.jsonl> [--lands]"""
import sys
import pathlib
import subprocess

R3 = pathlib.Path(__file__).resolve().parent.parent / "r3-verifier" / "repro_r3.py"
common = subprocess.run(["git", "-C", str(R3.parent), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                        capture_output=True, text=True, check=True).stdout.strip()
main = pathlib.Path(common).parent
RAW = main.with_name(main.name + "-evidence") / "issues" / "171-back-slow-url"
src = R3.read_text()
old = 'HERE.parent / "r1-verifier" / "www-extra", HERE.parent / "rf1-coder" / "www-extra"'
loop = "for i in range(1, 4):"
assert src.count(old) == 1 and src.count(loop) == 1
src = src.replace(old, 'RAW / "r1-verifier" / "www-extra", RAW / "rf1-coder" / "www-extra"')
src = src.replace(loop, "for i in range(1, 1):")
row_m = '[("open", f"{BASE}/bunextfr.html?bu=12000&r3=1")], s)'
assert src.count(row_m) == 1
if sys.argv[4:] == ["--lands"]:
    del sys.argv[4]
    src = src.replace(row_m, row_m[:-1] + ', then=("wait", "--text", "Same-page link"))')
exec(compile(src, str(R3), "exec"),
     {"__file__": str(R3), "__name__": "__main__", "RAW": RAW})
