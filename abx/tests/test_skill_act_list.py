"""#197: SKILL.md's "Every act command (`…`)" list tells agents which commands are paced, take `--dialog accept` and
print `url=`. It must name exactly the subcommands built on cli's act parent (the ones with `--dialog`), in parser
order; `select` and `upload` once joined the parser without joining the list (#184)."""
import argparse
import re
from pathlib import Path

from abx import cli

SKILL = Path(__file__).resolve().parents[2] / "skills" / "browser" / "SKILL.md"


def test_skill_lists_every_act_command_in_parser_order():
    documented = re.search(r"Every act command \(`([^`]*)`\)", SKILL.read_text()).group(1).split()
    subs = next(a for a in cli.parser()._actions if isinstance(a, argparse._SubParsersAction))
    acts = [name for name, sp in subs.choices.items() if any("--dialog" in a.option_strings for a in sp._actions)]
    assert documented == acts
