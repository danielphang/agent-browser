"""Same named profile, two working directories: which Chrome profile dir does each get? (no Chrome launched)"""
import os, sys
from pathlib import Path
from abx import cli
home = Path(sys.argv[1])
for cwd in sys.argv[2:]:
    os.chdir(cwd)
    profile, port, agent = cli.profile_settings({}, "work", home)
    print(f"cwd={cwd}  ->  profile={profile} port={port} agent={agent}")
