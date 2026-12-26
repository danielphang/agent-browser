"""chrome.parse_user_data_dir on listener command lines, for the build whose venv runs this file.

    <venv python> parse_probe.py
"""
from abx import chrome

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for cmd in [
    "",
    "ssh -N -L 9343:127.0.0.1:9222 build-box",
    "socat TCP-LISTEN:9343,fork,reuseaddr TCP:127.0.0.1:9222",
    "/opt/homebrew/bin/python3 repro.py /tmp/s main branch www",
    CHROME,
    f"{CHROME} --remote-debugging-port=9222",
    f"{CHROME} -psn_0_12345",
    f"{CHROME} --user-data-dir=/tmp/a b --remote-debugging-port=9222",
    "/Users/u/Applications/Google Chrome.app/Contents/MacOS/Google Chrome --remote-debugging-port=9222",
    "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary --remote-debugging-port=9222",
    f"{CHROME} https://example.test/",
    "/Volumes/Apps - Work/Google Chrome.app/Contents/MacOS/Google Chrome --remote-debugging-port=9222",
]:
    print(f"{cmd!r:110} -> {chrome.parse_user_data_dir(cmd)}")
