"""#171 r5 verifier: does the new line's advice hold? Row M of ../r3-verifier/repro_r3.py (a cross-site iframe's 12 s
beforeunload holds the back past the 10 s wait), with one more page before S, then a second `abx back` at once after
the first. The new line says "another back now goes one page further back": the tab should end on P, not S.
Runs repro_r3.py's harness (www-extra pages from the raw evidence folder, as ../c2-coder-loop6/regress_r3.py does)
with its rows cut and this row in their place.
Usage: python3 repro_twice.py <abx project dir> <label> <out.jsonl>"""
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
row_m = ('    s = f"{BASE}/back.html?nostore&r3=M1"\n'
         '    run("M: bound, bunextfr.html?bu=12000 (iframe beforeunload 12 s > 10 s wait), slow no-store S", 1, s,\n'
         '        [("open", f"{BASE}/bunextfr.html?bu=12000&r3=1")], s)\n')
anchor = 'www = RUN / "www"\n'
assert src.count(old) == 1 and src.count(loop) == 1 and src.count(row_m) == 1 and src.count(anchor) == 1
TWICE = '''
def twice():
    p, s, x = f"{BASE}/back.html?r3=P1", f"{BASE}/back.html?nostore&r3=M1", f"{BASE}/bunextfr.html?bu=12000&r3=1"
    exits = [abx("open", u)[0].returncode for u in (p, s, x)]
    b1, secs1 = abx("back")
    b2, secs2 = abx("back")
    exits += [b1.returncode, b2.returncode]
    time.sleep(15)
    t, _ = abx("snapshot")
    snap = t.stdout.strip().splitlines()
    tab = snap[1] if len(snap) > 1 else ""
    emit({"scenario": "M2: row M, then a second back at once", "exits": exits,
          "back1_stdout": b1.stdout, "back1_secs": round(secs1, 2), "back2_stdout": b2.stdout,
          "back2_secs": round(secs2, 2), "back2_stderr": b2.stderr[-300:], "tab_15s_later": tab,
          "tab_on_P": tab.startswith(f"{p} · "), "tab_on_S": tab.startswith(f"{s} · "),
          "server_gets_of_S": gets(s[len(BASE):]), "server_gets_of_P": gets(p[len(BASE):])})

'''
src = src.replace(old, 'RAW / "r1-verifier" / "www-extra", RAW / "rf1-coder" / "www-extra"')
src = src.replace(loop, "for i in range(1, 1):").replace(row_m, "    twice()\n").replace(anchor, TWICE + anchor)
exec(compile(src, str(R3), "exec"), {"__file__": str(R3), "__name__": "__main__", "RAW": RAW})
