"""Runs ../r3-verifier/repro_r3.py unchanged except for where it finds the www-extra pages of r1-verifier and rf1-coder:
slim.py moved them out of git, to the raw evidence folder beside the main checkout.
Usage: python3 regress_r3.py <abx project dir> <label> <out.jsonl>   (same as repro_r3.py)"""
import pathlib
import subprocess

R3 = pathlib.Path(__file__).resolve().parent.parent / "r3-verifier" / "repro_r3.py"
common = subprocess.run(["git", "-C", str(R3.parent), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                        capture_output=True, text=True, check=True).stdout.strip()
main = pathlib.Path(common).parent
RAW = main.with_name(main.name + "-evidence") / "issues" / "171-back-slow-url"
src = R3.read_text()
old = 'HERE.parent / "r1-verifier" / "www-extra", HERE.parent / "rf1-coder" / "www-extra"'
assert src.count(old) == 1 and (RAW / "r1-verifier" / "www-extra").is_dir() and (RAW / "rf1-coder" / "www-extra").is_dir()
exec(compile(src.replace(old, 'RAW / "r1-verifier" / "www-extra", RAW / "rf1-coder" / "www-extra"'), str(R3), "exec"),
     {"__file__": str(R3), "__name__": "__main__", "RAW": RAW})
