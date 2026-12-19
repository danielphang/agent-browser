"""#188: the gated integration run (stealth-check/t_abx.py) runs every abx command, so no command's only real-Chrome
proof is a side script that no workflow step runs, as stealth-check/t_upload.py was for `upload`."""
import ast
import re
from pathlib import Path

from abx import cli

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"


def test_t_abx_runs_every_abx_command():
    commands = set(re.search(r"\{(.+?)\}", cli.parser().format_usage()).group(1).split(","))
    run = {node.args[0].value for node in ast.walk(ast.parse(HARNESS.read_text()))
           if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "abx" and node.args
           and isinstance(node.args[0], ast.Constant)}
    assert {"open", "upload"} <= commands
    assert sorted(commands - run) == []
