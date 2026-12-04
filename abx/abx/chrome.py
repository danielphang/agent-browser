"""Chrome lifecycle (launch without keeping focus), frontmost-app restore, agent window and new-tab targets."""
import json
import re
import subprocess
import time
import urllib.request
from contextlib import suppress

CHROME_BUNDLE = "com.google.Chrome"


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
    """PID of the browser process listening on the debugging port (our Chrome, not the user's daily one)."""
    out = subprocess.run(["lsof", "-nP", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"], capture_output=True, text=True)
    return int(out.stdout.split()[0]) if out.stdout.split() else None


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


def ws_url(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=1) as r:
        return json.load(r)["webSocketDebuggerUrl"]


def ensure(port, profile):
    """Browser websocket URL; launches Chrome on `port` with `profile` first if nothing answers (waits <= 15 s)."""
    try:
        return ws_url(port)
    except OSError:
        before = frontmost()
        subprocess.run(["open", "-na", "Google Chrome", "--args", f"--user-data-dir={profile}",
                        f"--remote-debugging-port={port}", "--remote-debugging-address=127.0.0.1", "--no-first-run",
                        "--no-default-browser-check"], check=True)
    for _ in range(75):
        time.sleep(0.2)
        with suppress(OSError):
            url = ws_url(port)
            break
    else:
        raise RuntimeError(f"Chrome did not open port {port} within 15 s")
    end = time.monotonic() + 2  # Chrome may activate its first window after the port opens
    while time.monotonic() < end:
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
