"""What a relative ABX_PROFILE becomes: the guard's verdict (abx's cwd) vs the dir Chrome gets (`open` gives it cwd /).
Run from a scratch cwd: uv run --project <worktree>/abx python <this file>. Launches no Chrome."""
import os
from pathlib import Path

from abx import chrome, cli

rel = str(chrome.DEFAULT_DATA_DIR.relative_to("/"))
print("cwd:", os.getcwd())
print("ABX_PROFILE:", rel)
try:
    run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": os.getcwd(), "ABX_PROFILE": rel})
except cli.Fail as e:
    print(f"guard: refused, exit {e.code}: {e}")
else:
    argv_dir = run.profile
    as_chrome_sees_it = Path("/", argv_dir)
    print("guard: passed")
    print("Run.profile (goes into --user-data-dir):", argv_dir)
    print("that dir from Chrome's cwd /:", as_chrome_sees_it)
    print("is the everyday Chrome data dir:", cli.is_default_data_dir(as_chrome_sees_it))
