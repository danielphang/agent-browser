"""Verifier r1 repros for #19 that need no Chrome: call cli.profile_settings directly (nothing is launched)."""
import json, tempfile
from pathlib import Path
from abx import cli, chrome

home = Path(tempfile.mkdtemp())
def try_(label, env, name=None):
    try:
        print(f"{label}: ACCEPTED -> {cli.profile_settings(env, name, home)}")
    except cli.Fail as e:
        print(f"{label}: REFUSED code={e.code} -> {e}")

print("DEFAULT_DATA_DIR =", chrome.DEFAULT_DATA_DIR, "exists:", chrome.DEFAULT_DATA_DIR.exists())
# B: case variants of the everyday Chrome dir (APFS is case-insensitive: same directory on disk)
for d in ["~/Library/Application Support/Google/Chrome",
          "~/library/application support/google/chrome",
          "~/Library/Application Support/Google/chrome/Default"]:
    p = Path(d).expanduser()
    print(f"  {d!r} exists={p.exists()} samefile_as_default={p.exists() and p.samefile(chrome.DEFAULT_DATA_DIR) if p.exists() and not p.name=='Default' else 'n/a'}")
    try_(f"B ABX_PROFILE={d!r}", {"ABX_PROFILE": d})
(home / "profiles.json").write_text(json.dumps({"daily": {"dir": "~/library/application support/google/chrome", "port": 9339},
                                                "work": {"dir": "/tmp/w", "port": 9336}}))
try_("B registry daily (lower-case dir)", {}, "daily")
# C: same port written differently
try_("C ABX_PORT='09336' with profile work (port 9336)", {"ABX_PORT": "09336"}, "work")
