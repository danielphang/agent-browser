"""Out of scope: a "~name" profile dir (missing slash) through the real profile_settings, no Chrome."""
import sys
from pathlib import Path
from abx import cli
home = Path(sys.argv[1])
for env, name in (({"ABX_PROFILE": "~agent-chrome"}, None), ({}, "work")):
    try:
        print(env, name, "->", cli.profile_settings(env, name, home)[0])
    except cli.Fail as e:
        print(env, name, "-> Fail", e.code, e)
    except Exception as e:
        print(env, name, "-> uncaught", type(e).__name__, e)
