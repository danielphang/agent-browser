"""#282 mutants: each undoes one part of the fix in a scratch copy of abx/abx/cli.py; the named tests must fail.
usage: python mutants.py <scratch abx project dir>"""
import os, shutil, subprocess, sys
from pathlib import Path

proj = Path(sys.argv[1]); cli = proj / "abx" / "cli.py"; orig = cli.read_text()
# no bytecode cache: two same-size mutants written in the same second would otherwise share a stale .pyc
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
shutil.rmtree(cli.parent / "__pycache__", ignore_errors=True)
MUTANTS = [
    ("check_ref compares the URL again (main's rule)",
     'or not await shows(self.tab, snap.get("doc")):',
     'or snap.get("url") != (await self.tab.location())[0]:'),
    ("frame_tab skips the out-of-process frame's identity check",
     'if f["oopif"] and not await shows(tab, f.get("doc")):', 'if False:'),
    ("cmd_snapshot reads the page identity after its AX tree",
     '''        doc = await doc_of(self.tab)
        nodes = (await self.tab.send("Accessibility.getFullAXTree"))["nodes"]''',
     '''        nodes = (await self.tab.send("Accessibility.getFullAXTree"))["nodes"]
        doc = await doc_of(self.tab)'''),
    ("read_frames reads a frame's identity after its AX tree",
     '''                    doc = await doc_of(child) if oopif else None
                    sub = await child.ax_tree()''',
     '''                    sub = await child.ax_tree()
                    doc = await doc_of(child) if oopif else None'''),
    ("shows() lets two unknown identities match", "return doc is not None and await doc_of(tab) == doc",
     "return await doc_of(tab) == doc"),
]
try:
    for name, a, b in MUTANTS:
        assert orig.count(a) == 1, name
        cli.write_text(orig.replace(a, b))
        r = subprocess.run(["uv", "run", "--project", str(proj), "pytest", "-q", "-p", "no:cacheprovider",
                            str(proj / "tests" / "test_stale_ref.py")], capture_output=True, text=True, cwd=proj, env=env)
        failed = [l.split("::")[1].split(" ")[0] for l in r.stdout.splitlines() if l.startswith("FAILED")]
        print(f"## mutant: {name}\n[pytest exit {r.returncode}] {r.stdout.strip().splitlines()[-1]}")
        print("\n".join(f"  killed by {t}" for t in failed) or "  SURVIVED")
finally:
    cli.write_text(orig)
    r = subprocess.run(["uv", "run", "--project", str(proj), "pytest", "-q", "-p", "no:cacheprovider",
                        str(proj / "tests" / "test_stale_ref.py")], capture_output=True, text=True, cwd=proj, env=env)
    print(f"## unmutated copy\n[pytest exit {r.returncode}] {r.stdout.strip().splitlines()[-1]}")
