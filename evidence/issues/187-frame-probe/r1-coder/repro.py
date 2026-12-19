#!/usr/bin/env python3
"""#187 reproduction: which abx command makes the same-origin iframe's probe log foreign stack frames (B3), and what
do the two frame documents log as unfocused input?

Real `abx` commands on a scratch copy of stealth-check/www (frames.html tags its two iframes `same` and `cross`, so
their probe rows can be told apart) in a throwaway Chrome (port 9335, scratch profile, probe server on 8787). abx runs
from the project dir given (default: this worktree's abx). Run from the worktree root:

    uv run --project abx python evidence/issues/187-frame-probe/r1-coder/repro.py [ABX_PROJECT_DIR]

After each command (the same steps as t_abx.py check_frames) it prints each frame document's B3 `foreign` count, the
stack samples the probe kept, and its `inputs` / `inputUnfocused` counts. `--main-probe` puts main's probe.js rule
back in the scratch copy (every mousedown with `document.hasFocus()` false counts as unfocused, frames included).
With `--cross-site-first` the tab first opens a page on another site
(http://localhost:8787/page2.html), as t_abx.py's frames check follows its 429 check on http://[::1]:8772: the
`open` of frames.html then starts from a document in another renderer process.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
PROJECT = Path(ARGS[0]).resolve() if ARGS else ROOT / "abx"
CROSS_FIRST = "--cross-site-first" in sys.argv
MAIN_PROBE = "--main-probe" in sys.argv
RUN = Path(tempfile.mkdtemp(prefix="abx-187-"))
WWW = RUN / "www"
LOG = RUN / "probe.jsonl"
WEB = 8787
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="repro187")
ENV.pop("VIRTUAL_ENV", None)
FRAME_REF = re.compile(r'^\s*- (\S+) "(.*)" \[(f\d+e\d+)\]')


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJECT), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=120)
    url = next((ln for ln in p.stdout.splitlines() if ln.startswith("url=")), "")
    print(f"$ abx {' '.join(a)}\n  exit={p.returncode} line1={p.stdout.splitlines()[0] if p.stdout else ''!r} {url}",
          flush=True)
    return p


def fref(out, role, name):
    return next((m[3] for m in map(FRAME_REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


def b3():
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    for tag in ("same", "cross"):
        mine = [r for r in rows if r.get("tag") == tag]
        r = max(mine, key=lambda r: r["wall"]) if mine else None
        print(f"  {tag}: " + (f"foreign={r['b3']['foreign']} hooked={r['b3']['hooked']} samples={r['b3']['samples']} "
                              f"inputs={r['inputs']} inputUnfocused={r['inputUnfocused']}" if r else "no row"),
              flush=True)


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    shutil.copytree(ROOT / "stealth-check/www", WWW)
    page = WWW / "frames.html"
    src = page.read_text()
    tagged = src.replace('"frame.html?name=same"', '"frame.html?tag=same&name=same"').replace(
        "/frame.html?name=cross", "/frame.html?tag=cross&name=cross")
    assert tagged.count("tag=") == 2, "frames.html changed shape"
    page.write_text(tagged)
    if MAIN_PROBE:
        probe = WWW / "probe.js"
        rule = probe.read_text().replace(" && !(t==='mousedown' && window!==top)", "")
        assert rule != probe.read_text(), "probe.js changed shape"
        probe.write_text(rule)
    LOG.touch()
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/frames.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        head = subprocess.run(["git", "-C", str(PROJECT), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True).stdout.strip() or "(not a git checkout)"
        print(f"abx project: {PROJECT} (git HEAD {head}); probe rule: {'main' if MAIN_PROBE else 'branch'}",
              flush=True)
        if CROSS_FIRST:
            abx("open", f"http://localhost:{WEB}/page2.html")
        abx("open", BASE + "/frames.html")
        b3()
        s = abx("snapshot")
        for _ in range(10):
            if "f1e" in s.stdout and "f2e" in s.stdout:
                break
            time.sleep(0.5)
            s = abx("snapshot")
        b3()
        r = {(k, role): fref(s.stdout, role, f"{k} frame {what}") for k in ("same", "cross")
             for role, what in (("button", "button"), ("textbox", "field"))}
        for k in ("same", "cross"):
            abx("click", r[k, "button"])
            b3()
        for k in ("same", "cross"):
            abx("type", r[k, "textbox"], f"{k}Typed")
            b3()
        abx("snapshot")
        b3()
        for k in ("same", "cross"):
            abx("wait", "--text", f"{k} clicked trusted=true", "--timeout", "5")
            b3()
        abx("text")
        b3()
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
