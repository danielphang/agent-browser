"""Break one behaviour of stealth-check/www/wizard.html at a time and run check_wizard against it; restore the page.

    uv run --project abx python <this file> <worktree>   (lane ports: CDP 9351, web 8881, base $TMPDIR/abx-it-362)

Each mutation should fail the check named beside it and no other."""
import os
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
page = root / "stealth-check" / "www" / "wizard.html"
here = Path(__file__).resolve().parent
MUTATIONS = [  # (name, check it should fail, old text, new text)
    ("State shown before any country", 255, "<p id=state-row hidden>", "<p id=state-row>"),
    ("review step sends wizard-done.html with no Submit", 256, "$('nav').hidden = true;",
     "$('nav').hidden = true; fetch('wizard-done.html');"),
    ("email error shown under Next, away from Email", 257, "$('email-error').textContent = error;",
     "$('step-error').textContent = error;"),
    ("review leaves out State", 254, "...form.country.value === 'United States' ? [['State', form.state.value]] : [],",
     ""),
]
original = page.read_text()
env = dict(os.environ, ABX_IT_CDP_PORT="9351", ABX_IT_WEB_PORT="8881",
           ABX_IT_BASE=str(Path(os.environ["TMPDIR"]) / "abx-it-362"))
try:
    for name, want, old, new in MUTATIONS:
        assert original.count(old) == 1, old
        page.write_text(original.replace(old, new))
        p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "python", str(here / "run_check.py"), str(root),
                            "check_wizard"], env=env, capture_output=True, text=True, cwd=root)
        lines = [line for line in p.stdout.splitlines() if line.startswith(("PASS", "FAIL"))]
        failed = [254 + i for i, line in enumerate(lines) if line.startswith("FAIL")]
        print(f"== mutation: {name}\n-  {old}\n+  {new}\nexit {p.returncode}; FAIL checks {failed}; want [{want}]: "
              f"{'as expected' if failed == [want] else 'UNEXPECTED'}")
        for line in lines:
            print("   " + line[:400])
finally:
    page.write_text(original)
