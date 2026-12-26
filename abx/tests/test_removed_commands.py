"""#461: `forward`, `tabs`, `wait --url` and `wait --ref --value` were removed. Each is a usage error (exit 2) with
argparse's own message, before abx starts a run that could reach Chrome."""
import re

import pytest

from abx import cli


@pytest.mark.parametrize("argv, message", [
    (["forward"], "argument command: invalid choice: 'forward'"),
    (["tabs"], "argument command: invalid choice: 'tabs'"),
    (["wait", "--url", "sort=price"], "one of the arguments --text --gone --state is required"),
    (["wait", "--text", "3 flights", "--url", "sort=price"], "unrecognized arguments: --url sort=price"),
    (["wait", "--ref", "e12", "--value", "SFO"], "one of the arguments --text --gone --state is required"),
    (["wait", "--ref", "e12", "--state", "enabled", "--value", "SFO"], "unrecognized arguments: --value SFO")])
def test_a_removed_command_or_option_is_a_usage_error(monkeypatch, capsys, argv, message):
    monkeypatch.setattr(cli, "Run", lambda *a: pytest.fail(f"abx accepted {argv}"))
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    last = capsys.readouterr().err.splitlines()[-1]
    assert e.value.code == 2
    assert re.match(r"abx( wait)?: error: ", last) and message in last, last
