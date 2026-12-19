"""Apply one mutant at a time to a copy of abx/abx/cli.py and run tests/test_back_commit.py against it."""
import pathlib, shutil, subprocess, sys
W = pathlib.Path(sys.argv[1]); SP = pathlib.Path(sys.argv[2])
MUTANTS = {
    "gate removed (a same-URL back waits too)": ("return (new_url and await self.tab.read(ENTRY_JS, None, 0) == left",
                                                 "return (await self.tab.read(ENTRY_JS, None, 0) == left"),
    "location.href dropped from ENTRY_JS": ('ENTRY_JS = "[performance.timeOrigin, location.href]"',
                                            'ENTRY_JS = "[performance.timeOrigin]"'),
    "timeOrigin dropped from ENTRY_JS": ('ENTRY_JS = "[performance.timeOrigin, location.href]"',
                                         'ENTRY_JS = "[location.href]"'),
    "dropped-back check removed": (' == left\n                        and (await self.tab.send("Page.getNavigationHistory"))'
                                   '["currentIndex"] == back)', " == left)"),
    "10 s bound removed": ("while time.monotonic() < end and await pending():", "while await pending():"),
    "wait after a settle on the page being left removed": ("if await pending():", "if False:"),
}
for name, (old, new) in MUTANTS.items():
    tree = SP / "mutant"
    shutil.rmtree(tree, ignore_errors=True)
    shutil.copytree(W / "abx", tree, ignore=shutil.ignore_patterns(".venv", "__pycache__", ".pytest_cache"))
    cli = tree / "abx" / "cli.py"
    src = cli.read_text()
    assert src.count(old) == 1, name
    cli.write_text(src.replace(old, new))
    p = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_back_commit.py"], cwd=tree,
                       capture_output=True, text=True, timeout=300)
    print(f"## mutant: {name}\n- {old}\n+ {new}\nexit={p.returncode}")
    print("\n".join(l for l in p.stdout.splitlines() if l.startswith(("FAILED", "E  ")) or " passed" in l or " failed" in l))
    print()
