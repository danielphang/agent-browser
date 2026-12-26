"""The Chrome profile dir and port from `ABX_PROFILE` / `ABX_PORT`, a warning when the Chrome on the port runs
another user-data-dir, and never the default Chrome data dir."""
import json
from pathlib import Path

import pytest

from abx import chrome, cli

DEFAULT_DIR = Path("~/Library/Application Support/Google/Chrome").expanduser()


def run_with(home, env=None, argv=("snapshot",)):
    return cli.Run(cli.parser().parse_args(list(argv)), {"ABX_HOME": str(home), **(env or {})})


def test_nothing_set_keeps_the_defaults(tmp_path):
    run = run_with(tmp_path)
    assert (run.port, run.profile, run.agent) == (9222, Path("~/.agent-chrome").expanduser(), "main")


def test_abx_agent_names_the_window_and_its_state_file(tmp_path):
    run = run_with(tmp_path, {"ABX_AGENT": "golf"})
    assert run.agent == "golf" and run.state_path == tmp_path / "agents" / "golf.json"


def test_abx_profile_name_and_profiles_json_are_ignored(tmp_path):
    (tmp_path / "profiles.json").write_text(json.dumps({"work": {"dir": str(tmp_path / "work"), "port": 9336}}))
    run = run_with(tmp_path, {"ABX_PROFILE_NAME": "work"})
    assert (run.port, run.profile, run.agent) == (9222, Path("~/.agent-chrome").expanduser(), "main")


def test_the_profile_flag_is_a_usage_error(monkeypatch, capsys):
    monkeypatch.setattr(cli, "Run", lambda *a: pytest.fail("abx accepted --profile"))
    with pytest.raises(SystemExit) as e:
        cli.main(["--profile", "work", "snapshot"])
    assert e.value.code == 2
    assert capsys.readouterr().err.splitlines()[-1].startswith("abx: error: ")


def usage_error(home, env=None, argv=("snapshot",)):
    with pytest.raises(cli.Fail) as e:
        run_with(home, env, argv)
    assert e.value.code == 2
    return str(e.value)


@pytest.mark.parametrize("d", [str(DEFAULT_DIR), str(DEFAULT_DIR / "Default"),
                               "~/Library/Application Support/Google/Chrome/",
                               "~/library/application support/google/chrome",
                               "~/Library/Application Support/Google/chrome/Default"])
def test_default_chrome_data_dir_is_refused_from_env(tmp_path, d):
    """macOS folder names ignore case, so every spelling of the dir is the everyday Chrome's."""
    assert "default Chrome data dir" in usage_error(tmp_path, {"ABX_PROFILE": d})


@pytest.mark.skipif(not DEFAULT_DIR.exists(), reason="no everyday Chrome data dir on this Mac")
def test_default_chrome_data_dir_is_refused_by_another_path_to_the_same_folder(tmp_path):
    """/System/Volumes/Data/Users/... is a firmlink to the same folder, and resolve() keeps it as written."""
    alias = Path("/System/Volumes/Data") / DEFAULT_DIR.relative_to("/")
    assert "default Chrome data dir" in usage_error(tmp_path, {"ABX_PROFILE": str(alias / "Default")})


@pytest.mark.parametrize("port", ["92x2", "", "9²22"])
def test_non_numeric_port_is_a_usage_error(tmp_path, port):
    """'9²22' passes str.isdigit and still fails int()."""
    assert "ABX_PORT" in usage_error(tmp_path, {"ABX_PORT": port})


def test_non_numeric_port_prints_a_usage_error_not_a_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setenv("ABX_PORT", "92x2")
    monkeypatch.setattr(chrome, "ensure", lambda *a: pytest.fail("Chrome touched on a usage error"))
    with pytest.raises(SystemExit) as e:
        cli.main(["snapshot"])
    assert e.value.code == 2
    assert capsys.readouterr().out.splitlines() == ["error: ABX_PORT=92x2 is not a port number"]


def test_the_everyday_chrome_dir_exits_2_before_chrome_is_touched(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setenv("ABX_PROFILE", str(DEFAULT_DIR))
    monkeypatch.delenv("ABX_PORT", raising=False)
    monkeypatch.setattr(chrome, "ensure", lambda *a: pytest.fail("Chrome touched on a usage error"))
    with pytest.raises(SystemExit) as e:
        cli.main(["snapshot"])
    assert e.value.code == 2
    [line] = capsys.readouterr().out.splitlines()
    assert line.startswith("error: ") and "default Chrome data dir" in line


def test_relative_dir_is_taken_from_the_working_directory(tmp_path, monkeypatch):
    """Chrome launched by `open` runs with cwd /, so it must get the absolute dir the guard checked."""
    monkeypatch.chdir(tmp_path)
    assert run_with(tmp_path, {"ABX_PROFILE": "rel"}).profile == tmp_path / "rel"


def test_empty_profile_dir_is_a_usage_error(tmp_path):
    """Path('') is '.', which would make abx's working directory the Chrome profile."""
    assert "profile dir is empty" in usage_error(tmp_path, {"ABX_PROFILE": ""})


def test_default_chrome_data_dir_is_refused_relative_to_the_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir("/")
    assert "default Chrome data dir" in usage_error(tmp_path, {"ABX_PROFILE": str(DEFAULT_DIR.relative_to("/"))})


# ---- which profile the running Chrome uses ----------------------------------------------------------------------
CMD = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome --user-data-dir={} "
       "--remote-debugging-port=9336 --remote-debugging-address=127.0.0.1 --no-first-run --no-default-browser-check")


def test_parse_user_data_dir():
    assert chrome.parse_user_data_dir(CMD.format("/Users/u/.agent-chrome")) == Path("/Users/u/.agent-chrome")


def test_parse_user_data_dir_with_spaces_and_last_flag():
    assert chrome.parse_user_data_dir(CMD.format("/tmp/my profile")) == Path("/tmp/my profile")
    assert chrome.parse_user_data_dir("/x/Google Chrome --user-data-dir=/tmp/a b") == Path("/tmp/a b")


def test_no_flag_means_the_default_data_dir():
    assert chrome.parse_user_data_dir("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") == DEFAULT_DIR


def test_user_data_dir_reads_the_process_listening_on_the_port(monkeypatch):
    monkeypatch.setattr(chrome, "chrome_pid", lambda port: 4242 if port == 9336 else None)

    class Out:
        stdout = CMD.format("/tmp/work") + "\n"
    calls = []
    monkeypatch.setattr(chrome.subprocess, "run", lambda argv, **kw: calls.append(argv) or Out)
    assert chrome.user_data_dir(9336) == Path("/tmp/work")
    assert "4242" in calls[0]
    assert chrome.user_data_dir(9999) is None


@pytest.mark.parametrize("profile", [None, "work"])
def test_a_chrome_with_another_profile_on_the_port_prints_the_warning(tmp_path, monkeypatch, profile):
    """#460: ABX_PORT alone expects the default ~/.agent-chrome, as when nothing is set."""
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: tmp_path / "other" if port == 9338 else None)
    env = {"ABX_PORT": "9338"} | ({"ABX_PROFILE": str(tmp_path / profile)} if profile else {})
    expected = tmp_path / profile if profile else Path("~/.agent-chrome").expanduser()
    run = run_with(tmp_path, env)
    run.check_profile()
    assert len(run.lines) == 1
    assert run.lines[0].startswith(f"warning: the Chrome on port 9338 runs profile {tmp_path / 'other'}, not {expected}")


@pytest.mark.parametrize("profile", [None, "work"])
@pytest.mark.parametrize("listener, warns", [
    ("ssh -N -L 9343:127.0.0.1:9222 build-box", False),
    ("socat TCP-LISTEN:9343,fork,reuseaddr TCP:127.0.0.1:9222", False),
    ("/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary --remote-debugging-port=9343", False),
    ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", True),
    ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome --remote-debugging-port=9343", True),
])
def test_only_google_chrome_without_a_user_data_dir_runs_the_everyday_profile(tmp_path, monkeypatch, listener, warns,
                                                                               profile):
    """A tunnel or port forward to a Chrome elsewhere, or another Chrome build, has no --user-data-dir that tells its
    profile, so abx prints no warning; Google Chrome without one runs the everyday Chrome's data dir (V460-1)."""
    monkeypatch.setattr(chrome, "chrome_pid", lambda port: 4242 if port == 9343 else None)
    monkeypatch.setattr(chrome, "command_line", lambda pid: listener if pid == 4242 else "")
    run = run_with(tmp_path, {"ABX_PORT": "9343"} | ({"ABX_PROFILE": str(tmp_path / profile)} if profile else {}))
    run.check_profile()
    if warns:
        assert len(run.lines) == 1
        assert run.lines[0].startswith(f"warning: the Chrome on port 9343 runs profile {DEFAULT_DIR}, not ")
    else:
        assert run.lines == []


@pytest.mark.parametrize("actual", ["same", "symlink", "unknown"])
def test_match_prints_nothing(tmp_path, monkeypatch, actual):
    (tmp_path / "work").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "work")
    seen = {"same": tmp_path / "work", "symlink": tmp_path / "link", "unknown": None}[actual]
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: seen)
    run = run_with(tmp_path, {"ABX_PROFILE": str(tmp_path / "work")})
    run.check_profile()
    assert run.lines == []
