"""profile_settings at the fix, no Chrome: which dir does each profiles.json "dir" spelling give, from cwd <scratch>/repoA?"""
import json, os, sys
from pathlib import Path
from abx import cli, chrome
scratch = Path(sys.argv[1])
os.chdir(scratch / "repoA")
default_rel = os.path.relpath(chrome.DEFAULT_DATA_DIR, scratch / "home")
cases = [("relative", "work-chrome", {}), ("absolute", str(scratch / "abs-chrome"), {}), ("tilde", "~/.agent-chrome-x", {}),
         ("empty", "", {}), ("default data dir relative to home", default_rel, {}),
         ("relative + matching ABX_PROFILE", "work-chrome", {"ABX_PROFILE": str(scratch / "home/work-chrome")}),
         ("relative + ABX_PROFILE relative to cwd", "work-chrome", {"ABX_PROFILE": "work-chrome"})]
for label, d, env in cases:
    (scratch / "home/profiles.json").write_text(json.dumps({"work": {"dir": d, "port": 9336}}))
    try:
        out = f"profile={cli.profile_settings(env, 'work', scratch / 'home')[0]}"
    except cli.Fail as e:
        out = f"Fail code {e.code}: {e}"
    print(f"{label:40} dir={d!r:50} env={env} -> {out}")
os.chdir(scratch)
(scratch / "home/profiles.json").write_text(json.dumps({"work": {"dir": "work-chrome", "port": 9336}}))
print(f"{'relative, ABX_HOME=home given relative':40} cwd=<scratch> -> profile={cli.profile_settings({}, 'work', Path('home'))[0]}")
