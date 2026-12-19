"""#172 rvf1 verifier: what Chrome profile dir does a named profile get, through the real cli.profile_settings?
Usage: python named_cases.py <base>   (base holds home/, repoA/, repoB/). No Chrome is launched."""
import os, sys
from pathlib import Path
from abx import cli

base = Path(sys.argv[1])
home = base / "home"


def case(label, cwd, entry, env=None):
    (home / "profiles.json").write_text('{"work": %s}' % entry)
    os.chdir(cwd)
    try:
        profile, port, agent = cli.profile_settings(env or {}, "work", home)
        out = f"profile={profile} port={port}"
    except cli.Fail as e:
        out = f"Fail(code={e.code}) {e}"
    except Exception as e:
        out = f"{type(e).__name__}: {e}"
    print(f"{label:<44} cwd={Path(cwd).name:<6} -> {out}".replace(str(base), "<base>"))


rel = '{"dir": "work-chrome", "port": 9336}'
for cwd in (base / "repoA", base / "repoB"):
    case("relative dir", cwd, rel)
for cwd in (base / "repoA", base / "repoB"):
    case("relative dir, ABX_PROFILE=<home>/work-chrome", cwd, rel, {"ABX_PROFILE": str(home / "work-chrome")})
case("relative dir, ABX_PROFILE=<cwd>/work-chrome", base / "repoA", rel, {"ABX_PROFILE": str(base / "repoA" / "work-chrome")})
case("relative dir with ..", base / "repoA", '{"dir": "../shared-chrome", "port": 9336}')
case("absolute dir", base / "repoA", '{"dir": "%s", "port": 9336}' % (base / "abs-chrome"))
case("~ dir", base / "repoA", '{"dir": "~/.abx-rvf1-never-created", "port": 9336}')
case("empty dir", base / "repoA", '{"dir": "", "port": 9336}')
print("repoA, repoB contents:", sorted(os.listdir(base / "repoA")), sorted(os.listdir(base / "repoB")))
