"""#309 mutants: each undoes one part of the fix in a scratch copy of abx/abx/cli.py; some named test must fail.
usage: python mutants.py <scratch abx project dir>"""
import os, shutil, subprocess, sys
from pathlib import Path

proj = Path(sys.argv[1]); cli = proj / "abx" / "cli.py"; orig = cli.read_text()
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
shutil.rmtree(cli.parent / "__pycache__", ignore_errors=True)
TESTS = ["tests/test_stale_ref.py", "tests/test_world.py", "tests/test_status.py", "tests/test_prerender.py"]
MUTANTS = [
    ("act does not check the ref again after the pacing wait (main's order)",
     "        if self.ref_checked:\n            await self.check_ref()\n", ""),
    ("check_ref checks the page only, not the frames attached so far",
     '''        docs = [(self.tab, snap.get("doc"))] + [(tab, snap["frames"][key - 1].get("doc"))
                                                for key, tab in self.frame_tabs.items() if tab.oopif]''',
     '''        docs = [(self.tab, snap.get("doc"))]'''),
    ("check_ref compares an attached frame with the page's document",
     'snap["frames"][key - 1].get("doc")', 'snap.get("doc")'),
    ("act checks a ref on every act, `open` and `press` included",
     "        if self.ref_checked:\n            await self.check_ref()\n",
     "        await self.check_ref()\n"),
]
def run():
    return subprocess.run(["uv", "run", "--project", str(proj), "pytest", "-q", "-p", "no:cacheprovider", *TESTS],
                          capture_output=True, text=True, cwd=proj, env=env)
try:
    for name, a, b in MUTANTS:
        assert orig.count(a) == 1, name
        cli.write_text(orig.replace(a, b))
        r = run()
        failed = [l.split(" ")[1] for l in r.stdout.splitlines() if l.startswith("FAILED")]
        print(f"## mutant: {name}\n[pytest exit {r.returncode}] {r.stdout.strip().splitlines()[-1]}")
        print("\n".join(f"  killed by {t}" for t in failed) or "  SURVIVED")
finally:
    cli.write_text(orig)
    r = run()
    print(f"## unmutated copy\n[pytest exit {r.returncode}] {r.stdout.strip().splitlines()[-1]}")
