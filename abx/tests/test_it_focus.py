"""#168: the integration harness's focus checks (stealth-check/t_abx.py), fed recorded-shape data instead of a run.

Chrome itself comes to the front when a trusted click opens a target=_blank tab, so every such click (step 8 and the
two #106 leave-guard clicks) is reported as INFO and gated on the front coming back, never counted as a steal. The
harness gives the front back by PID when the app recorded before launch is the operator's Chrome, which shares the test
Chrome's bundle id."""
import importlib.util
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from abx import chrome

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"
OPERATOR, TEST_CHROME = 111, 222
NO_STEAL = "focus: no focus steal during commands (lsappinfo)"
NEWTAB_INFO = "focus: new-tab (target=_blank) click activates Chrome?"
RESTORED = "focus: frontmost app restored after new-tab click"

LAUNCH = (("open", "http://127.0.0.1:8771/index.html?tag=it"), "ok\n", 0.0, 1.0)
CLICK_P2 = (("click", "e19"), "ok\nnew tab: http://127.0.0.1:8771/page2.html?tag=p2\n", 10.0, 12.5)
LG1 = (("click", "e8"), "ok\nnew tab: http://127.0.0.1:8771/leaveguard.html\n", 20.0, 22.5)
LG2 = (("click", "e8"), "ok\nnew tab: http://127.0.0.1:8771/leaveguard.html\n", 25.0, 27.5)
ARM = (("click", "e3"), "ok\n", 28.2, 29.0)
RUN = [LAUNCH, CLICK_P2, (("snapshot",), "ok\n", 12.6, 13.0), LG1, (("back",), "ok\n", 22.6, 23.5),
       (("snapshot",), "ok\n", 24.0, 24.5), LG2, (("snapshot",), "ok\n", 27.6, 28.0), ARM, (("back",), "ok\n", 29.2, 30.0)]
NEWTABS = [CLICK_P2, LG1, LG2]


@pytest.fixture
def t(tmp_path, monkeypatch):
    """A fresh copy of the harness module, unlocked screen, the operator's Chrome frontmost before launch."""
    monkeypatch.setattr(sys, "argv", [str(HARNESS)])
    monkeypatch.setenv("ABX_IT_BASE", str(tmp_path))
    spec = importlib.util.spec_from_file_location("t_abx_under_test", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.PRE_FRONT.update(pid=OPERATOR, bundle="com.google.Chrome")
    return mod


def while_running(cmd, before=0.5, after=-0.3):
    """The interval the test Chrome is frontmost around `cmd`: from `before` s after it starts to `after` s past its end
    (negative: abx put the front back before returning)."""
    return cmd[2] + before, cmd[3] + after


def focus_lines(t, chrome_front, cmds=RUN):
    """Run the harness's focus checks on `cmds` and lsappinfo samples every 0.1 s: the test Chrome frontmost inside the
    `chrome_front` intervals, the operator's app otherwise. Returns {check name: [(status, detail)]}."""
    t.CMDS.extend(t.R(argv, 0, out, "", t0, t1) for argv, out, t0, t1 in cmds)
    t.SAMPLES.extend((i / 10, TEST_CHROME if any(a <= i / 10 <= b for a, b in chrome_front) else OPERATOR, TEST_CHROME)
                     for i in range(600))
    t.check_focus(LAUNCH[3])
    return {name: [(st, d) for st, n, d, _ in t.RESULTS if n == name] for name in (NO_STEAL, NEWTAB_INFO, RESTORED)}


def statuses(lines):
    return [st for st, _ in lines]


def test_every_new_tab_click_is_info_not_a_steal(t):
    lines = focus_lines(t, [while_running(c) for c in NEWTABS])
    assert statuses(lines[NO_STEAL]) == ["PASS"], lines[NO_STEAL]
    assert statuses(lines[NEWTAB_INFO]) == ["INFO"] * 3
    for (_, detail), cmd in zip(lines[NEWTAB_INFO], ["click e19", "click e8", "click e8"]):
        assert cmd in detail and "stole=True" in detail, detail
    assert statuses(lines[RESTORED]) == ["PASS"] * 3, lines[RESTORED]


def test_a_steal_by_any_other_command_still_fails(t):
    lines = focus_lines(t, [while_running(c) for c in NEWTABS] + [while_running(ARM, 0.4, -0.1)])
    [(status, detail)] = lines[NO_STEAL]
    assert status == "FAIL"
    assert "'click e3'" in detail and "e8" not in detail and "e19" not in detail, detail


@pytest.mark.parametrize("left", range(3))
def test_chrome_left_in_front_after_any_new_tab_click_fails(t, left):
    front = [while_running(c, after=1.2 if i == left else -0.3) for i, c in enumerate(NEWTABS)]
    lines = focus_lines(t, front)
    assert statuses(lines[RESTORED]) == ["FAIL" if i == left else "PASS" for i in range(3)], lines[RESTORED]


def test_front_put_back_by_the_harness_is_not_a_restore_by_abx(t):
    """abx left Chrome in front after the leave-guard click; the harness's own restore before the next command put the
    operator's app back, so the samples 0.7-1.0 s later look restored."""
    t.HARNESS_RESTORES.append(LG1[3] + 0.1)
    lines = focus_lines(t, [while_running(c, after=0.25 if c is LG1 else -0.3) for c in NEWTABS])
    assert statuses(lines[RESTORED]) == ["PASS", "FAIL", "PASS"], lines[RESTORED]


def test_no_new_tab_click_fails_the_restored_check(t):
    lines = focus_lines(t, [], cmds=[c for c in RUN if c not in NEWTABS])
    assert statuses(lines[RESTORED]) == ["FAIL"]


def test_samples_that_never_saw_a_front_pid_fail(t):
    """chrome.frontmost() lost the pid (lsappinfo output with no `pid =`), so every sample has front pid None while
    the test Chrome sits in front. A focus monitor that saw no app must fail the focus checks, not pass them."""
    t.CMDS.extend(t.R(argv, 0, out, "", t0, t1) for argv, out, t0, t1 in RUN)
    t.SAMPLES.extend((i / 10, None, TEST_CHROME) for i in range(600))
    t.check_focus(LAUNCH[3])
    results = {name: [st for st, n, _, _ in t.RESULTS if n == name] for name in (NO_STEAL, RESTORED)}
    assert results == {NO_STEAL: ["FAIL"], RESTORED: ["FAIL"] * 3}, t.RESULTS


@pytest.mark.parametrize("bundle", ["com.google.Chrome", "com.mitchellh.ghostty"])
def test_harness_gives_the_front_back_to_the_app_recorded_before_launch(t, monkeypatch, bundle):
    """The test Chrome is in front before a command; the app recorded before launch must come back. When that app is
    the operator's Chrome, `open -b com.google.Chrome` cannot tell it from the test Chrome: it must go by PID."""
    t.PRE_FRONT.update(pid=OPERATOR, bundle=bundle)
    ran = []

    def fake_run(argv, **kw):
        ran.append(list(argv))
        out = {"pgrep": f"{TEST_CHROME}\n",
               "lsappinfo": f'ASN:0x0-0x1:\n    bundleID="com.google.Chrome"\n    pid = {TEST_CHROME} type="Foreground"\n'}
        return subprocess.CompletedProcess(argv, 0, out.get(argv[0], ""), "")

    monkeypatch.setattr(t.subprocess, "run", fake_run)
    monkeypatch.setattr(t.time, "sleep", lambda s: None)
    before = time.time()
    t.restore_front_if_chrome()
    assert [a for a in ran if a[0] not in ("pgrep", "lsappinfo")] == [chrome.activate_cmd(OPERATOR, bundle)]
    [restored_at] = t.HARNESS_RESTORES
    assert before <= restored_at <= time.time()


def test_test_chrome_pid_is_the_browser_process_among_its_helpers(t, tmp_path):
    """#271: Chrome's helpers run with the browser's --user-data-dir. With a renderer on a lower pid than the browser,
    the harness took the renderer for the test Chrome: "launch: exact Chrome flags" read the renderer's argv, and the
    focus monitor sampled its pid. Stand-in processes carry a real run's browser and renderer command lines, and the
    profile holds the SingletonLock Chrome writes."""
    def start(binary, *flags):
        exe = tmp_path / binary
        exe.parent.mkdir(parents=True)
        exe.write_text("import time\ntime.sleep(60)\n")
        return subprocess.Popen([sys.executable, str(exe), *flags])

    profile = f"--user-data-dir={t.PROFILE}"
    renderer = start("Google Chrome Helper (Renderer).app/Contents/MacOS/Google Chrome Helper (Renderer)",
                     "--type=renderer", profile)
    browser = start("Google Chrome.app/Contents/MacOS/Google Chrome", profile, f"--remote-debugging-port={t.CDP_PORT}")
    (t.PROFILE / "SingletonLock").symlink_to(f"{socket.gethostname()}-{browser.pid}")
    try:
        assert t.chrome_main_pid() == browser.pid, f"renderer={renderer.pid}"
    finally:
        for p in (renderer, browser):
            p.kill()
            p.wait()
