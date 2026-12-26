"""Chrome lifecycle (launch without keeping focus), frontmost-app restore, agent window and new-tab targets."""
import http.client
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import suppress
from pathlib import Path

CHROME_BUNDLE = "com.google.Chrome"
# The everyday Chrome's data dir: abx never uses it (Chrome 136+ refuses the debugging port there anyway).
DEFAULT_DATA_DIR = Path("~/Library/Application Support/Google/Chrome").expanduser()


class Unavailable(Exception):
    """abx cannot reach Chrome on the port and will not launch one; the message says why and what to do."""


def parse_front(text):
    """(pid, bundle id) from `lsappinfo info -only pid -only bundleid` output; None for missing fields."""
    pid = re.search(r"\bpid\s*=\s*(\d+)", text)
    bundle = re.search(r'bundleID="([^"]+)"', text)
    return (int(pid.group(1)) if pid else None), (bundle.group(1) if bundle else None)


def frontmost():
    """(pid, bundle id) of the frontmost macOS app."""
    asn = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    return parse_front(subprocess.run(["lsappinfo", "info", "-only", "pid", "-only", "bundleid", asn],
                                      capture_output=True, text=True).stdout)


def chrome_pid(port):
    """PID of the browser process listening on the debugging port (our Chrome, not the user's daily one); None if
    lsof takes over 2 s. `-b` skips the stat calls that hang while a network mount does not answer (#173)."""
    try:
        pids = subprocess.run(["lsof", "-b", "-nP", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"], capture_output=True,
                              text=True, timeout=2).stdout.split()
    except subprocess.TimeoutExpired:
        return None
    return int(pids[0]) if pids else None


def parse_user_data_dir(cmdline):
    """The --user-data-dir in a command line (may contain spaces). Without one, Google Chrome runs the default data
    dir; any other program, such as a tunnel or port forward to a Chrome elsewhere or another Chrome build, gives None
    (dir unknown)."""
    if m := re.search(r"--user-data-dir=(.+?)(?= --|$)", cmdline.strip()):
        return Path(m.group(1))
    return DEFAULT_DATA_DIR if cmdline.split(" -")[0].endswith("/Contents/MacOS/Google Chrome") else None


def command_line(pid):
    return subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()


def user_data_dir(port):
    """Profile dir of the Chrome listening on `port`, read from its command line with `ps` (not CDP); None if no pid
    or the dir is unknown."""
    return parse_user_data_dir(command_line(pid)) if (pid := chrome_pid(port)) else None


def profile_pid(profile):
    """PID of the Chrome running `profile`: the one its SingletonLock (-> `<host>-<pid>`) names, if that process has
    this --user-data-dir. Chrome leaves the lock behind when it crashes, and the pid may since be another program."""
    with suppress(OSError, ValueError):
        pid = int(os.readlink(Path(profile) / "SingletonLock").rpartition("-")[2])
        if (found := parse_user_data_dir(command_line(pid))) and found.resolve() == Path(profile).resolve():
            return pid
    return None


def should_restore(before_pid, after_pid, agent_chrome_pid):
    """Our Chrome came to the front during a command and something else was frontmost before it."""
    return bool(before_pid and agent_chrome_pid and after_pid == agent_chrome_pid and before_pid != agent_chrome_pid)


def activate_cmd(pid, bundle):
    """argv that brings the app back: `open -b` (proven here) unless it is another Chrome, then by PID via JXA."""
    if bundle and bundle != CHROME_BUNDLE:
        return ["open", "-b", bundle]
    js = (f'ObjC.import("Cocoa"); $.NSRunningApplication.runningApplicationWithProcessIdentifier({int(pid)})'
          '.activateWithOptions($.NSApplicationActivateIgnoringOtherApps)')
    return ["osascript", "-l", "JavaScript", "-e", js]


def restore_front(before, port):
    """If our Chrome took the front from `before` = (pid, bundle), give it back; re-check after 300 ms, retry once."""
    for _ in range(2):
        if not should_restore(before[0], frontmost()[0], chrome_pid(port)):
            return
        subprocess.run(activate_cmd(*before), capture_output=True)
        time.sleep(0.3)


def listener(port):
    """` (pid P: <command>)` for the process listening on `port`, to name it in an error; empty if none is found."""
    return f" (pid {pid}: {command_line(pid)})" if (pid := chrome_pid(port)) else ""


def ws_url(port):
    """Browser websocket URL of the Chrome on `port`; None if nothing listens there. OSError if something listens but
    gave no answer: slow, hung up (RemoteDisconnected, also an HTTPException), or not accepting (macOS resets
    connections to a full listen queue, surfacing as a reset, a broken pipe or EINVAL). Unavailable if what answered
    is not Chrome's /json/version. Asked directly: a proxy named in the environment or by macOS would answer for Chrome
    (#281)."""
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with direct.open(f"http://127.0.0.1:{port}/json/version", timeout=1) as r:
            url = json.load(r)["webSocketDebuggerUrl"]
        if isinstance(url, str) and url:
            return url
    except urllib.error.HTTPError:
        pass
    except urllib.error.URLError as e:
        if isinstance(e.reason, ConnectionRefusedError):
            return None
        raise
    except http.client.RemoteDisconnected:
        raise
    except (ValueError, KeyError, TypeError, http.client.HTTPException):
        pass
    raise Unavailable(f"port {port} is in use by another program{listener(port)}; free it or use another port")


def launch(port, profile):
    """Start Chrome on `port` with `profile`; returns the app that was frontmost before."""
    if pid := profile_pid(profile):  # a launch would only open a window in that Chrome
        raise Unavailable(f"Chrome pid {pid} already runs profile {profile} but does not answer on port {port}; "
                          "quit it and retry")
    before = frontmost()
    subprocess.run(["open", "-na", "Google Chrome", "--args", f"--user-data-dir={profile}",
                    f"--remote-debugging-port={port}", "--remote-debugging-address=127.0.0.1", "--no-first-run",
                    "--no-default-browser-check"], check=True)
    return before


def ensure(port, profile):
    """Browser websocket URL of the Chrome on `port`, waiting up to 15 s for one to answer. Launches Chrome with
    `profile` only when nothing listens on the port, so a slow Chrome never gets a second launch (#177)."""
    before, end = None, time.monotonic() + 15
    while True:
        try:
            if url := ws_url(port):
                break
        except OSError:
            pass
        else:
            if before is None:
                before = launch(port, profile)
        if time.monotonic() > end:
            raise Unavailable(f"nothing answered on port {port} within 15 s{listener(port)}")
        time.sleep(0.2)
    end = time.monotonic() + 2  # Chrome may activate its first window after the port opens
    while before and time.monotonic() < end:
        restore_front(before, port)
        time.sleep(0.2)
    return url


async def create_agent_target(send):
    r = await send("Target.createTarget", {"url": "about:blank", "newWindow": True, "focus": False})
    return r["targetId"]


def pick_new_tab(before, after, current_target_id):
    """A new page opened by our tab (Chrome sets openerId even for rel=noopener), else None."""
    known = {t["targetId"] for t in before}
    return next((t["targetId"] for t in after if t["type"] == "page" and t["targetId"] not in known
                 and t.get("openerId") == current_target_id), None)
