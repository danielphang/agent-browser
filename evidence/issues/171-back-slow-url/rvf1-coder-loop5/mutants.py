"""Apply one mutant at a time to a copy of abx/abx/cli.py and run tests/test_back_commit.py against it.
Usage: python3 mutants.py <worktree> <scratch dir>"""
import pathlib, shutil, subprocess, sys
W = pathlib.Path(sys.argv[1]); SP = pathlib.Path(sys.argv[2])
LOOP = ("                while time.monotonic() < end:\n"
        "                    await asyncio.sleep(0.2)\n"
        "                    if not await pending():\n"
        "                        if note:\n"
        "                            self.lines.remove(note)\n"
        "                        return await self.settle()\n")
MUTANTS = {
    "RV3-1: the first settle's note kept": ("                        if note:\n"
                                            "                            self.lines.remove(note)\n", ""),
    "RV3-2: settle again when the wait runs out (the loop as at 51d0b06, notes still dropped)": (
        LOOP, "                while time.monotonic() < end and await pending():\n"
              "                    await asyncio.sleep(0.2)\n"
              "                if note:\n"
              "                    self.lines.remove(note)\n"
              "                await self.settle()\n"),
    "same-URL gate removed": ("if new_url and await pending():", "if await pending():"),
    "10 s bound removed": ("while time.monotonic() < end:", "while True:"),
    "wait removed": ("if new_url and await pending():", "if False:"),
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
    print(f"## mutant: {name}\n- {old.strip()}\n+ {new.strip()}\nexit={p.returncode}")
    print("\n".join(l for l in p.stdout.splitlines() if l.startswith(("FAILED", "E  ")) or " passed" in l or " failed" in l))
    print()
