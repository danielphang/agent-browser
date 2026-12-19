"""#109: after an act lands on a host that has a notes file (skills/browser/sites/<host>.md, SKILL.md "Site notes"),
abx prints `site notes: <path>` once per agent and host. Fakes stand in for Chrome; a temp dir stands in for sites/."""
import asyncio
import json
from pathlib import Path

from abx import chrome, cli
from abx.page import Tab


class FakeCDP:
    """Just enough of Chrome for Run.act: the tab's location is `href`, no new tab, no challenge, no new document."""

    def __init__(self, href):
        self.href = href

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.href}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):  # #11: acts enable Page for JS dialogs
            return {}
        assert method == "Runtime.evaluate", method
        expr = params["expression"]
        if expr == cli.DOC_JS:
            return {"result": {"value": [1.0, 200]}}
        if expr == "[location.href, document.title]":
            return {"result": {"value": [self.href, "Title"]}}
        return {"result": {"value": ["Title", []]}}  # Tab.challenge: title, frames


def act_on(tmp_path, monkeypatch, sites, href, state=None):
    """Run one `open href` act against the fake with `sites` as the notes folder; return the Run."""
    monkeypatch.setattr(cli, "SITES", sites)
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    run = cli.Run(cli.parser().parse_args(["open", href or "https://example.com/"]), {"ABX_HOME": str(tmp_path / "home"), "ABX_PACE": "0"})
    run.state = state if state is not None else {}
    cdp = FakeCDP(href)
    run.cdp, run.tab = cdp, Tab(cdp, "T", "S")

    async def go():
        pass
    asyncio.run(run.act("open", go, "example.com"))
    return run


def notes_dir(tmp_path, *hosts):
    sites = tmp_path / "sites"
    sites.mkdir()
    for h in hosts:
        (sites / f"{h}.md").write_text("# notes\n")
    return sites


def test_points_at_the_notes_file_right_after_the_url_line(tmp_path, monkeypatch):
    sites = notes_dir(tmp_path, "example.com")
    run = act_on(tmp_path, monkeypatch, sites, "https://example.com/page")
    i = run.lines.index("url=https://example.com/page title=Title")
    assert run.lines[i + 1] == f"site notes: {sites / 'example.com.md'}"


def test_host_is_named_without_www(tmp_path, monkeypatch):
    sites = notes_dir(tmp_path, "example.com")
    run = act_on(tmp_path, monkeypatch, sites, "https://www.Example.com/x")
    assert f"site notes: {sites / 'example.com.md'}" in run.lines


def test_said_once_per_agent_and_host(tmp_path, monkeypatch):
    sites = notes_dir(tmp_path, "example.com", "other.org")
    state = {}
    first = act_on(tmp_path, monkeypatch, sites, "https://example.com/a", state)
    assert any(l.startswith("site notes:") for l in first.lines)
    again = act_on(tmp_path, monkeypatch, sites, "https://example.com/b", state)
    assert not any(l.startswith("site notes:") for l in again.lines)
    other = act_on(tmp_path, monkeypatch, sites, "https://other.org/", state)
    assert f"site notes: {sites / 'other.org.md'}" in other.lines


def test_told_hosts_survive_in_the_agent_state_file(tmp_path, monkeypatch):
    """The once-per-host memory lives in the agent state that Run.close writes, so a later command remembers it."""
    sites = notes_dir(tmp_path, "example.com")
    first = act_on(tmp_path, monkeypatch, sites, "https://example.com/a")
    first.state_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(first.close())
    later = cli.Run(cli.parser().parse_args(["open", "https://example.com/b"]), {"ABX_HOME": str(tmp_path / "home")})
    state = json.loads(later.state_path.read_text())
    again = act_on(tmp_path, monkeypatch, sites, "https://example.com/b", state)
    assert not any(l.startswith("site notes:") for l in again.lines)


def test_no_line_when_the_host_has_no_notes(tmp_path, monkeypatch):
    sites = notes_dir(tmp_path, "example.com")
    run = act_on(tmp_path, monkeypatch, sites, "https://nonotes.test/")
    assert not any(l.startswith("site notes:") for l in run.lines)


def test_no_line_when_the_url_is_unreadable(tmp_path, monkeypatch):
    sites = notes_dir(tmp_path, "example.com")
    (sites / ".md").write_text("not a host\n")
    run = act_on(tmp_path, monkeypatch, sites, "")
    assert not any(l.startswith("site notes:") for l in run.lines)


def test_default_sites_folder_is_the_shipped_skills_one():
    """SKILL.md: notes live in skills/browser/sites/ in this repo, next to the skill file."""
    repo = Path(__file__).resolve().parents[2]
    assert cli.SITES == repo / "skills" / "browser" / "sites"
    assert (cli.SITES / "baylandsgolflinks.com.md").is_file()
