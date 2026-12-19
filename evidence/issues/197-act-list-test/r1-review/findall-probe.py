"""Reviewer r1 probe: does a findall form of test_skill_act_list.py line 14 catch what the search form misses?
Run from abx/: uv run python ../evidence/issues/197-act-list-test/r1-review/findall-probe.py"""
import argparse, re
from pathlib import Path
from abx import cli

skill = (Path.cwd().parent / "skills" / "browser" / "SKILL.md").read_text()
subs = next(a for a in cli.parser()._actions if isinstance(a, argparse._SubParsersAction))
acts = [n for n, sp in subs.choices.items() if any("--dialog" in a.option_strings for a in sp._actions)]
PAT = r"Every act command \(`([^`]*)`\)"
cases = {"branch": skill,
         "second-stale-sentence": skill + "\nEvery act command (`open click`) is stale here.\n",
         "reworded": skill.replace("Every act command (", "Each act command (")}
for name, text in cases.items():
    try:
        m = re.search(PAT, text)
        search = "pass" if m.group(1).split() == acts else "fail (AssertionError)"
    except AttributeError as e:
        search = f"fail ({type(e).__name__}: {e})"
    found = [s.split() for s in re.findall(PAT, text)]
    findall = "pass" if found == [acts] else f"fail (assert {found} == [acts])"
    print(f"{name}: search form -> {search}; findall form -> {findall}")
