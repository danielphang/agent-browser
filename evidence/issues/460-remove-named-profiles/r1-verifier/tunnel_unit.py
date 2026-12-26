"""check_profile with ABX_PORT alone when the listener on the port is not Chrome (an ssh tunnel to a Chrome).

    <venv python> tunnel_unit.py
"""
from abx import chrome, cli

chrome.chrome_pid = lambda port: 4242
chrome.command_line = lambda pid: "ssh -N -L 9343:127.0.0.1:9222 build-box"
print(f"chrome.user_data_dir(9343) -> {chrome.user_data_dir(9343)}")
for env in ({"ABX_PORT": "9343"}, {"ABX_PORT": "9343", "ABX_PROFILE": "~/.agent-chrome"}):
    run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": "/tmp/abx-unused", **env})
    run.check_profile()
    print(f"{env}: lines={run.lines}")
