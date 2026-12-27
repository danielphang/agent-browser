"""#171 c2-coder-loop6: each condition of cmd_back's wait, removed one at a time; which tests catch it.
Usage (from the worktree root): uv run --project abx python <this file>. Restores abx/abx/cli.py at the end."""
import pathlib
import subprocess

CLI = pathlib.Path("abx/abx/cli.py")
ORIG = CLI.read_text()
MUTANTS = {
    "no history check (drop and RV4-1)": ('                h = await self.tab.send("Page.getNavigationHistory")\n'
                                          '                return h["entries"][h["currentIndex"]]["url"] == now["url"]\n',
                                          "                return True\n"),
    "history check by entry id, not URL (the merge's)": ('return h["entries"][h["currentIndex"]]["url"] == now["url"]',
                                                         'return h["entries"][h["currentIndex"]]["id"] == now["id"]'),
    "no page read (ENTRY_JS)": ("                if await self.tab.read(ENTRY_JS, None, 0) != left:\n"
                                "                    return False\n", ""),
    "no back-to-another-URL precondition": ('if left and left[1] != now["url"] and await pending():',
                                            "if left and await pending():"),
    "no unready guard (#334)": ("left = None if self.unready else await self.tab.read(ENTRY_JS, None, 0)",
                                "left = await self.tab.read(ENTRY_JS, None, 0)"),
}
TESTS = ["tests/test_back_commit.py", "tests/test_hung_page.py", "tests/test_slow_page.py", "tests/test_back_close.py"]
try:
    for name, (old, new) in MUTANTS.items():
        assert ORIG.count(old) == 1, name
        CLI.write_text(ORIG.replace(old, new))
        r = subprocess.run(["uv", "run", "pytest", "-q", "-n", "12", *TESTS], cwd="abx", capture_output=True, text=True)
        failed = [ln.split(" - ")[0] for ln in r.stdout.splitlines() if ln.startswith("FAILED ")]
        print(f"MUTANT {name}: exit {r.returncode}; {r.stdout.strip().splitlines()[-1]}")
        for f in failed:
            print(f"  {f}")
finally:
    CLI.write_text(ORIG)
