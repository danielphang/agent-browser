"""Break one behaviour at a time, in abx or in the #361 fixture pages, run check_tabs_journey against it, restore the file.

    uv run --project abx python <this file> <worktree> [i,j,...]   (lane A2 ports: CDP 9350, web 8871, base
    $TMPDIR/abx-it-a2; the optional list runs only those mutations, numbered from 0)

Each mutation should fail the checks named beside it and no other (280, the focus check, is not exercised on a locked
screen). Adapted from evidence/issues/359-shop-journey/r1-coder/mutate.py."""
import os
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
CLI, DETAIL = "abx/abx/cli.py", "stealth-check/www/tabsdetail.html"
MUTATIONS = [  # (name, checks it should fail, file, old text, new text)
    ("abx: `wait --text` returns at once, without the text", [278], CLI,
     "while not (found := await self.tab.read(has, None, 0)):", "while False:"),
    ("abx: `back` closes the tab without printing `closed tab:`", [278, 279], CLI,
     '        self.lines.append(f"closed tab: {closed}")\n', ""),
    ("abx: `abx tabs` does not mark the current tab", [279], CLI,
     '(" (current)" if tid == chain[0] else "")', '""'),
    ("abx: `click` does not switch to the tab a link opened", [278, 279], CLI,
     "            tid = chrome.pick_new_tab(before, after, self.tab.target_id)\n",
     "            tid = None\n"),
    ("fixture: the slow deal never draws its price", [278], DETAIL,
     "addEventListener('load', () => setTimeout(show, 5000));", ""),
    ("fixture: the redirect's first page loads the probe too (a static script tag)", [281], DETAIL,
     "  document.head.append(Object.assign(document.createElement('script'), {src: 'probe.js'}));\n}\n</script>\n",
     "}\n</script>\n<script src=probe.js></script>\n"),
    ("fixture: the deal pages load no probe", [281], DETAIL,
     "  document.head.append(Object.assign(document.createElement('script'), {src: 'probe.js'}));\n", ""),
]
pick = [int(i) for i in sys.argv[2].split(",")] if len(sys.argv) > 2 else range(len(MUTATIONS))
originals = {f: (root / f).read_text() for f in (CLI, DETAIL)}
env = dict(os.environ, ABX_IT_CDP_PORT="9350", ABX_IT_WEB_PORT="8871",
           ABX_IT_BASE=str(Path(os.environ["TMPDIR"]) / "abx-it-a2"))
try:
    for name, want, file, old, new in [MUTATIONS[i] for i in pick]:
        assert originals[file].count(old) == 1, old
        (root / file).write_text(originals[file].replace(old, new))
        p = subprocess.run(["uv", "run", "-q", "--project", str(root / "abx"), "python", str(here / "run_check.py"),
                            str(root), "check_tabs_journey"], env=env, capture_output=True, text=True, cwd=root)
        (root / file).write_text(originals[file])
        lines = [line for line in p.stdout.splitlines() if line.startswith(("PASS", "FAIL", "NOT-EXERCISED"))]
        failed = [278 + i for i, line in enumerate(lines) if line.startswith("FAIL")]
        print(f"== mutation: {name}\n   {file}\n-  {old!r}\n+  {new!r}\nexit {p.returncode}; FAIL checks {failed}; "
              f"want {want}: {'as expected' if failed == want else 'UNEXPECTED'}", flush=True)
        for line in lines:
            print("   " + line[:700], flush=True)
finally:
    for file, text in originals.items():
        (root / file).write_text(text)
