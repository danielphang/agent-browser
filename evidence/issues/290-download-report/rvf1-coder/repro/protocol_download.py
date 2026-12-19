"""#290 R290-1: what Chrome's own /json/protocol says about the download events and the commands that switch them on.

Run from the worktree root: uv run --project abx python evidence/issues/290-download-report/rvf1-coder/repro/protocol_download.py
Launches a throwaway headless Chrome on 9348 with a scratch profile (never 9222, never ~/.agent-chrome), reads
/json/version and /json/protocol, prints every download event and command with its flags and descriptions, then quits.
"""
import json
import shutil
import subprocess
import tempfile
import time
import urllib.request

PORT = 9348
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
profile = tempfile.mkdtemp(prefix="abx-290-protocol-")
chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                           "--no-first-run", "--no-default-browser-check", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try:
            version = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
            break
        except OSError:
            time.sleep(0.1)
    print("Browser:", version["Browser"], "Protocol-Version:", version["Protocol-Version"])
    domains = {d["domain"]: d for d in json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/protocol"))["domains"]}
    for domain in ("Page", "Browser"):
        for kind in ("events", "commands"):
            for item in domains[domain].get(kind, []):
                if "ownload" not in item["name"]:
                    continue
                print(f"\n{domain}.{item['name']} ({kind[:-1]}): deprecated={item.get('deprecated', False)} "
                      f"experimental={item.get('experimental', False)}")
                print(f"  description: {item.get('description', '')!r}")
                for p in item.get("parameters", []):
                    print(f"  param {p['name']}: optional={p.get('optional', False)} "
                          f"deprecated={p.get('deprecated', False)} description={p.get('description', '')!r}")
finally:
    chrome.terminate()
    chrome.wait(10)
    shutil.rmtree(profile, ignore_errors=True)
