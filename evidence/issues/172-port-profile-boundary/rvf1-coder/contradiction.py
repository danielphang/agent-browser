"""A relative profiles.json dir with ABX_PROFILE set to <home>/<dir>: same dir or a contradiction? (no Chrome)"""
import os, sys
from pathlib import Path
from abx import cli
home, cwd = Path(sys.argv[1]), sys.argv[2]
os.chdir(cwd)
try:
    print("profile =", cli.profile_settings({"ABX_PROFILE": str(home / "work-chrome")}, "work", home)[0])
except cli.Fail as e:
    print(f"Fail code {e.code}: {e}")
