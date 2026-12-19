"""Compare SKILL.md's "Every act command (`...`)" list with the abx subcommands built on the `act` parent.

Usage: uv run --project <checkout>/abx python check_act_list.py <checkout>/skills/browser/SKILL.md
The `act` parent is the one that adds `--dialog`, so a subcommand with `--dialog` runs through act().
Exit 0 when the two lists are equal (same names, same order), 1 otherwise.
"""
import argparse
import re
import sys

from abx import cli

skill = open(sys.argv[1]).read()
documented = re.search(r"Every act command \(`([^`]*)`\)", skill).group(1).split()
subs = next(a for a in cli.parser()._actions if isinstance(a, argparse._SubParsersAction))
parsed = [name for name, sp in subs.choices.items()
          if any("--dialog" in a.option_strings for a in sp._actions)]
print("abx.cli from:", cli.__file__)
print("SKILL.md   :", " ".join(documented))
print("parser act :", " ".join(parsed))
print("missing from SKILL.md:", sorted(set(parsed) - set(documented)) or "none")
print("not act commands     :", sorted(set(documented) - set(parsed)) or "none")
sys.exit(0 if documented == parsed else 1)
