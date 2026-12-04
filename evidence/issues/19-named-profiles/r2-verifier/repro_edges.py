"""r2 verifier: profile_settings / check_profile edge cases (no Chrome is started; nothing touches a real profile).
uv run --project abx python evidence/issues/19-named-profiles/r2-verifier/repro_edges.py <scratch dir>"""
import json, os, sys
from pathlib import Path
from types import SimpleNamespace
from abx import cli, chrome

S = Path(sys.argv[1]); home = S / "home"; home.mkdir(parents=True, exist_ok=True)
D = chrome.DEFAULT_DATA_DIR
link = S / "link-to-default"
if not link.exists():
    link.symlink_to(D)  # a symlink only; nothing is read or written through it
(home / "profiles.json").write_text(json.dumps({
    "work": {"dir": str(S / "work"), "port": 9336},
    "daily_lower": {"dir": "~/library/application support/google/chrome/default", "port": 9336},
    "daily_link": {"dir": str(link), "port": 9336},
    "rel": {"dir": "relprof", "port": 9339},
    "neg": {"dir": str(S / "neg"), "port": -5},
}))

def run(env, argv=("snapshot",)):
    args = cli.parser().parse_args(list(argv))
    try:
        r = cli.Run(args, {"ABX_HOME": str(home), **env})
        return f"ACCEPTED profile={r.profile} port={r.port} agent={r.agent} any_profile={r.any_profile}"
    except cli.Fail as e:
        return f"REFUSED code={e.code}: {e}"

cases = [
  ("A1 env lower-case default dir", {"ABX_PROFILE": "~/library/application support/google/chrome"}),
  ("A2 env UPPER-case default dir", {"ABX_PROFILE": "~/LIBRARY/APPLICATION SUPPORT/GOOGLE/CHROME/Default"}),
  ("A3 env double slash + dot-dot", {"ABX_PROFILE": "~/Library//Application Support/Google/Chrome/../Chrome/"}),
  ("A4 env symlink -> default dir", {"ABX_PROFILE": str(link)}),
  ("A5 env firmlink path", {"ABX_PROFILE": "/System/Volumes/Data" + str(D)}),
  ("A6 env firmlink lower-case", {"ABX_PROFILE": ("/System/Volumes/Data" + str(D)).lower()}),
  ("A7 registry lower-case default/default", {"ABX_PROFILE_NAME": "daily_lower"}),
  ("A8 registry symlink -> default", {"ABX_PROFILE_NAME": "daily_link"}),
  ("A9 env sibling 'Chrome Beta' (other channel, not the default dir)", {"ABX_PROFILE": "~/Library/Application Support/Google/Chrome Beta"}),
  ("A10 env ~/.agent-chrome (must be accepted)", {"ABX_PROFILE": "~/.agent-chrome"}),
  ("A11 env prefix-only name 'ChromeX' (must be accepted)", {"ABX_PROFILE": str(S / "Google" / "ChromeX")}),
  ("B1 ABX_PORT=09336 with work", {"ABX_PROFILE_NAME": "work", "ABX_PORT": "09336"}),
  ("B2 ABX_PORT=9337 with work", {"ABX_PROFILE_NAME": "work", "ABX_PORT": "9337"}),
  ("B3 ABX_PORT=' 9336' with work", {"ABX_PROFILE_NAME": "work", "ABX_PORT": " 9336"}),
  ("B4 ABX_PORT='' with work", {"ABX_PROFILE_NAME": "work", "ABX_PORT": ""}),
  ("C1 ABX_PORT alone", {"ABX_PORT": "9338"}),
  ("C2 ABX_PORT + ABX_PROFILE", {"ABX_PORT": "9338", "ABX_PROFILE": str(S / "x")}),
  ("C3 ABX_PROFILE_NAME='' + ABX_PORT", {"ABX_PROFILE_NAME": "", "ABX_PORT": "9338"}),
  ("D1 registry relative dir (cwd-dependent)", {"ABX_PROFILE_NAME": "rel"}),
  ("D2 registry negative port", {"ABX_PROFILE_NAME": "neg"}),
  ("E1 --profile flag wins over env", {"ABX_PROFILE_NAME": "nope"}, ("--profile", "work", "snapshot")),
]
for c in cases:
    print(f"{c[0]}: {run(*c[1:])}")

# F: ABX_PORT alone skips the check entirely, even when the Chrome on the port is the everyday data dir
# (simulated: chrome.user_data_dir patched to return DEFAULT_DATA_DIR, as parse_user_data_dir does for no flag).
chrome.user_data_dir = lambda port: chrome.DEFAULT_DATA_DIR
for label, env in [("F1 ABX_PORT alone, Chrome on port runs the everyday dir", {"ABX_PORT": "9338"}),
                   ("F2 default env, Chrome on port runs the everyday dir", {})]:
    r = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(home), **env})
    r.check_profile()
    print(f"{label}: lines={r.lines}")
