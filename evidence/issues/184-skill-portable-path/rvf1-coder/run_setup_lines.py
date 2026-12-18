"""Paste SKILL.md's three setup lines into sh the way an agent fills them in, on a copy whose path has a space.

Usage: python3 -I run_setup_lines.py <checkout> <SKILL.md to test> <empty work dir>
Copies <checkout>'s HEAD to "<work dir>/My Projects/agent-browser" with <SKILL.md to test> in it, then runs each line
from / with <this skill's directory> = the copy's .claude/skills/browser link, <root> = the copy's real path and
… = --help. uv tool install goes to UV_TOOL_DIR/UV_TOOL_BIN_DIR under <work dir>, not the user's uv tools.
Exit 0 when every line exits 0 and realpath prints the copy's root.
"""
import os
import re
import shutil
import subprocess
import sys

checkout, skill_md, work = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3])
root = os.path.join(work, "My Projects", "agent-browser")
os.makedirs(root)
archive = subprocess.run(["git", "-C", checkout, "archive", "HEAD"], capture_output=True, check=True).stdout
subprocess.run(["tar", "-x", "-C", root], input=archive, check=True)
shutil.copy(skill_md, os.path.join(root, "skills", "browser", "SKILL.md"))

text = open(skill_md).read()
lines = [re.search(pattern, text).group(1) for pattern in (
    r"`(realpath [^`]*)`",
    r"`(uv run --project [^`]*<root>[^`]*)`",
    r"`(uv tool install --editable [^`]*)`",
)]
env = dict(os.environ, UV_TOOL_DIR=os.path.join(work, "tools"), UV_TOOL_BIN_DIR=os.path.join(work, "bin"))
print(f"SKILL.md under test: {skill_md}\ncopy root: {root}\n")
ok = True
for line in lines:
    cmd = (line.replace("<this skill's directory>", os.path.join(root, ".claude", "skills", "browser"))
           .replace("<root>", root).replace("…", "--help"))
    run = subprocess.run(["sh", "-c", cmd], cwd="/", env=env, capture_output=True, text=True)
    print(f"# SKILL.md writes: {line}\n$ {cmd}\n{run.stdout}{run.stderr}[exit {run.returncode}]")
    ok &= run.returncode == 0
    if line.startswith("realpath"):
        same = run.stdout.strip() == root
        print(f"prints the copy root: {same}")
        ok &= same
    print()
print("ALL LINES PASS" if ok else "SOME LINE FAILED")
sys.exit(0 if ok else 1)
