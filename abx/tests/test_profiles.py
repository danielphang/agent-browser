"""#19 named profiles: `$ABX_HOME/profiles.json` (name -> dir, port), `ABX_PROFILE_NAME` / `abx --profile NAME`,
a warning when the Chrome on the port runs another user-data-dir, and never the default Chrome data dir."""
import json
from pathlib import Path

import pytest

from abx import chrome, cli

DEFAULT_DIR = Path("~/Library/Application Support/Google/Chrome").expanduser()


def registry(home, **profiles):
    (home / "profiles.json").write_text(json.dumps(profiles))


def run_with(home, env=None, argv=("snapshot",)):
    return cli.Run(cli.parser().parse_args(list(argv)), {"ABX_HOME": str(home), **(env or {})})


def test_no_name_keeps_the_defaults(tmp_path):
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


def test_env_name_picks_dir_port_and_agent(tmp_path):
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336})
    run = run_with(tmp_path, {"ABX_PROFILE_NAME": "work"})
    assert (run.port, run.profile, run.agent) == (9336, tmp_path / "work", "work")
    assert run.state_path == tmp_path / "agents" / "work.json"


def test_flag_wins_over_env_and_expands_home(tmp_path):
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336}, play={"dir": "~/.agent-chrome-play", "port": 9337})
    run = run_with(tmp_path, {"ABX_PROFILE_NAME": "work"}, ["--profile", "play", "snapshot"])
    assert (run.port, run.profile, run.agent) == (9337, Path("~/.agent-chrome-play").expanduser(), "play")


def test_abx_agent_still_names_the_window(tmp_path):
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336})
    run = run_with(tmp_path, {"ABX_PROFILE_NAME": "work", "ABX_AGENT": "golf"})
    assert run.agent == "golf" and run.port == 9336


def test_matching_env_vars_are_allowed_with_a_name(tmp_path):
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336})
    run = run_with(tmp_path, {"ABX_PROFILE_NAME": "work", "ABX_PORT": "9336", "ABX_PROFILE": str(tmp_path / "work")})
    assert run.port == 9336


def test_port_is_compared_as_a_number(tmp_path):
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336})
    assert run_with(tmp_path, {"ABX_PROFILE_NAME": "work", "ABX_PORT": "09336"}).port == 9336


def usage_error(home, env=None, argv=("snapshot",)):
    with pytest.raises(cli.Fail) as e:
        run_with(home, env, argv)
    assert e.value.code == 2
    return str(e.value)


def test_unknown_name_lists_the_known_ones(tmp_path):
    registry(tmp_path, work={"dir": "/x", "port": 9336}, play={"dir": "/y", "port": 9337})
    msg = usage_error(tmp_path, {"ABX_PROFILE_NAME": "wrok"})
    assert "wrok" in msg and "play" in msg and "work" in msg


def test_name_without_a_registry_is_a_usage_error(tmp_path):
    assert "profiles.json" in usage_error(tmp_path, argv=["--profile", "work", "snapshot"])


@pytest.mark.parametrize("entry", [{"dir": "/x"}, {"port": 9336}, {"dir": "/x", "port": "9336"}, "nope"])
def test_bad_entry_is_a_usage_error(tmp_path, entry):
    registry(tmp_path, work=entry)
    assert "work" in usage_error(tmp_path, {"ABX_PROFILE_NAME": "work"})


@pytest.mark.parametrize("var,value", [("ABX_PORT", "9222"), ("ABX_PROFILE", "/somewhere/else")])
def test_conflicting_env_var_is_a_usage_error(tmp_path, var, value):
    """The walkthrough's bug: a wrong combination silently used whatever Chrome was on the port."""
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336})
    assert var in usage_error(tmp_path, {"ABX_PROFILE_NAME": "work", var: value})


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


def test_default_chrome_data_dir_is_refused_from_registry(tmp_path):
    registry(tmp_path, daily={"dir": "~/Library/Application Support/Google/Chrome", "port": 9336})
    assert "default Chrome data dir" in usage_error(tmp_path, {"ABX_PROFILE_NAME": "daily"})


def test_usage_error_exits_2_before_chrome_is_touched(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setattr(chrome, "ensure", lambda *a: pytest.fail("Chrome touched on a usage error"))
    with pytest.raises(SystemExit) as e:
        cli.main(["--profile", "nope", "snapshot"])
    assert e.value.code == 2
    assert capsys.readouterr().out.splitlines()[0].startswith("error: ")


@pytest.mark.parametrize("port", ["92x2", "", "9²22"])
@pytest.mark.parametrize("name", [None, "work"])
def test_non_numeric_port_is_a_usage_error(tmp_path, port, name):
    """'9²22' passes str.isdigit and still fails int()."""
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336})
    env = {"ABX_PORT": port} | ({"ABX_PROFILE_NAME": name} if name else {})
    assert "ABX_PORT" in usage_error(tmp_path, env)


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


@pytest.mark.parametrize("env", [{"ABX_PROFILE": "rel"}, {"ABX_PROFILE_NAME": "work"}])
def test_relative_dir_is_taken_from_the_working_directory(tmp_path, monkeypatch, env):
    """Chrome launched by `open` runs with cwd /, so it must get the absolute dir the guard checked."""
    registry(tmp_path, work={"dir": "rel", "port": 9336})
    monkeypatch.chdir(tmp_path)
    assert run_with(tmp_path, env).profile == tmp_path / "rel"


def test_relative_registry_dir_is_taken_from_the_folder_of_profiles_json(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    registry(home, work={"dir": "work-chrome", "port": 9336})
    for cwd in ("repoA", "repoB"):
        (tmp_path / cwd).mkdir()
        monkeypatch.chdir(tmp_path / cwd)
        for env in ({}, {"ABX_PROFILE": str(home / "work-chrome")}):
            assert run_with(home, {"ABX_PROFILE_NAME": "work", **env}).profile == home / "work-chrome"


@pytest.mark.parametrize("env", [{"ABX_PROFILE": ""}, {"ABX_PROFILE_NAME": "blank"}])
def test_empty_profile_dir_is_a_usage_error(tmp_path, env):
    """Path('') is '.', which would make abx's working directory the Chrome profile."""
    registry(tmp_path, blank={"dir": "", "port": 9336})
    assert "profile dir is empty" in usage_error(tmp_path, env)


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


def test_mismatch_prints_a_warning(tmp_path, monkeypatch):
    registry(tmp_path, work={"dir": str(tmp_path / "work"), "port": 9336})
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: tmp_path / "play")
    run = run_with(tmp_path, {"ABX_PROFILE_NAME": "work"})
    run.check_profile()
    assert len(run.lines) == 1 and run.lines[0].startswith("warning: ")
    assert str(tmp_path / "play") in run.lines[0] and str(tmp_path / "work") in run.lines[0] and "9336" in run.lines[0]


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


@pytest.mark.parametrize("actual", ["same", "symlink", "unknown"])
def test_match_prints_nothing(tmp_path, monkeypatch, actual):
    (tmp_path / "work").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "work")
    seen = {"same": tmp_path / "work", "symlink": tmp_path / "link", "unknown": None}[actual]
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: seen)
    run = run_with(tmp_path, {"ABX_PROFILE": str(tmp_path / "work")})
    run.check_profile()
    assert run.lines == []


def test_abx_port_alone_means_whatever_chrome_is_on_that_port(tmp_path, monkeypatch):
    """README: a Chrome you started yourself is `ABX_PORT=N`; its profile is not ~/.agent-chrome and that is fine."""
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: tmp_path / "by-hand")
    run = run_with(tmp_path, {"ABX_PORT": "9338"})
    run.check_profile()
    assert run.lines == []
