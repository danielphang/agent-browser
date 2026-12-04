"""abx is macOS-only (#24): on another OS it must say so on line 1 and exit 1 before touching Chrome."""
import pytest

from abx import chrome, cli


@pytest.mark.parametrize("platform", ["linux", "win32"])
def test_main_refuses_non_macos(platform, monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(cli.sys, "platform", platform)
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setattr(chrome, "ensure", lambda *a: pytest.fail("Chrome touched on an unsupported OS"))
    with pytest.raises(SystemExit) as e:
        cli.main(["snapshot"])
    assert e.value.code == 1
    assert capsys.readouterr().out.splitlines()[0].startswith("error: abx supports macOS only")
