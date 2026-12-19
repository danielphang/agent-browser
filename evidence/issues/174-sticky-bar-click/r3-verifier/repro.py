#!/usr/bin/env python3
"""#174 verifier r3: coder rf2's repro.py plus case D1 at the end (nothing else changed). Coder rf2: verifier r2's repro.py, unchanged but for that line. Verifier r2 (copy of r1-verifier/repro.py; adds case C1 at the end). Verifier r1: the same real `abx` commands against main's abx and the branch's abx, on local pages only
(stealth-check/www plus this folder's www/), in a throwaway Chrome (port 9335, scratch profile, probe server on 8783).

    uv run --project abx python <this file> <abx project dir> <label>

Prints each command's exit code and first line, then what the page's probe saw (wheel events, programmatic scrolls,
mousedowns with clientY, scrollY). Cases: the issue's three (sticky.html), hover under the footer, and paths the unit
tests do not cover (iframe under the parent's header, a pane under a page header with the pointer resting on the
header or beside the pane, a header taller than a quarter of the viewport, a non-modal dialog).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[3]
ABX, LABEL = Path(sys.argv[1]).resolve(), sys.argv[2]
RUN = Path(tempfile.mkdtemp(prefix=f"abx-174v-{LABEL}-"))
WWW = RUN / "www"
shutil.copytree(WT / "stealth-check/www", WWW)
for f in (HERE / "www").iterdir():
    shutil.copy(f, WWW / f.name)
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict({k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="verify174")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]')


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=RUN, timeout=120)
    print(f"$ abx {' '.join(a)}\n  exit={p.returncode} line1={p.stdout.splitlines()[0] if p.stdout else ''!r}"
          f"{' stderr=' + repr(p.stderr.strip()[-200:]) if p.stderr.strip() else ''}", flush=True)
    return p


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


def probe(tag):
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
    return max(rows, key=lambda r: r["wall"]) if rows else {}


def report(tag, target):
    time.sleep(1.5)
    p = probe(tag)
    x = p.get("x", {})
    downs = [(c["el"], c["y"]) for c in x.get("clicks", [])]
    print(f"  probe[{tag}]: inner={p.get('inner')} scrollY={p.get('scrollY')} wheels={x.get('wheels')} "
          f"scrollNoWheel={x.get('scrollNoWheel')} untrustedInput={p.get('untrustedInput')} "
          f"mousedowns(el,clientY)={downs} target {target!r} pressed={any(d[0] == target for d in downs)}", flush=True)


def snap_click(tag, role, name, verb="click"):
    s = abx("snapshot")
    return abx(verb, ref(s.stdout, role, name))


def main():
    srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        rev = subprocess.run(["git", "-C", str(ABX), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        mod = subprocess.run(["uv", "run", "--project", str(ABX), "python", "-c",
                              "import abx.page, hashlib; f = abx.page.__file__; "
                              "print(f, hashlib.sha1(open(f, 'rb').read()).hexdigest())"],
                             env=ENV, capture_output=True, text=True, cwd=RUN)
        print(f"abx project: {ABX} label={LABEL} git={rev.stdout.strip() or '(exported tree)'}\n"
              f"abx.page loaded: {mod.stdout.strip() or mod.stderr.strip()[-300:]}")

        print("\n== A1 issue: row under the sticky header, after `abx scroll down 300`")
        abx("open", BASE + "/sticky.html?tag=hdr")
        abx("scroll", "down", "300")
        snap_click("hdr", "button", "Row under header")
        report("hdr", "hdrrow")

        print("\n== A2 issue: row under the fixed footer, fresh load; the one retry SKILL.md allows")
        abx("open", BASE + "/sticky.html?tag=ftr")
        if snap_click("ftr", "button", "Row under footer").returncode:
            snap_click("ftr", "button", "Row under footer")
        report("ftr", "ftrrow")

        print("\n== A3 issue: link in the footer band under a full-page backdrop")
        abx("open", BASE + "/sticky.html?tag=bd&backdrop=1")
        snap_click("bd", "link", "Footer link")
        report("bd", "ftrlink")

        print("\n== B1 hover: row under the fixed footer, fresh load (press=False path)")
        abx("open", BASE + "/sticky.html?tag=hov")
        snap_click("hov", "button", "Row under footer", verb="hover")
        report("hov", "ftrrow")

        print("\n== B2 iframe: button in a same-origin frame under the parent's sticky header, after `scroll down 400`")
        abx("open", BASE + "/v-iframe.html?tag=ifr")
        abx("scroll", "down", "400")
        snap_click("ifr", "button", "Frame target")
        report("ifr", "-")
        report("ifr-in", "ftarget")

        print("\n== B3 pane under a page header, pointer parked beside the pane (`hover Side link`)")
        abx("open", BASE + "/v-pane-header.html?tag=pside")
        snap_click("pside", "link", "Side link", verb="hover")
        snap_click("pside", "button", "Pane target")
        report("pside", "target")

        print("\n== B4 pane under a page header, pointer parked on the header inside the pane's box (`hover Header link`)")
        abx("open", BASE + "/v-pane-header.html?tag=phdr")
        snap_click("phdr", "link", "Header link", verb="hover")
        snap_click("phdr", "button", "Pane target")
        report("phdr", "target")

        print("\n== B5 header taller than a quarter of the viewport, after `scroll down 300`")
        abx("open", BASE + "/v-tall-header.html?tag=tall")
        abx("scroll", "down", "300")
        time.sleep(1.5)
        print(f"  before click: scrollY={probe('tall').get('scrollY')} wheels={probe('tall').get('x', {}).get('wheels')}")
        snap_click("tall", "button", "Row under tall header")
        report("tall", "target")

        print("\n== B6 non-modal dialog (not spanning) over a row, after `scroll down 600`")
        abx("open", BASE + "/v-dialog.html?tag=dlg")
        abx("scroll", "down", "600")
        time.sleep(1.5)
        print(f"  before click: scrollY={probe('dlg').get('scrollY')} wheels={probe('dlg').get('x', {}).get('wheels')}")
        snap_click("dlg", "button", "Row behind dialog")
        report("dlg", "target")
        print("\n== C1 iframe that cannot scroll, under its OWN fixed header, after `scroll down 500` (coder rf1 C1)")
        abx("open", BASE + "/v-c1.html?tag=c1")
        abx("scroll", "down", "500")
        time.sleep(1.5)
        b = probe("c1")
        print(f"  before click: scrollY={b.get('scrollY')} wheels={b.get('x', {}).get('wheels')} "
              f"scrollNoWheel={b.get('x', {}).get('scrollNoWheel')}")
        snap_click("c1", "button", "Frame bar target")
        report("c1", "-")
        report("c1-in", "ftarget")

        print("\n== D1 pane 20 px from its top under a page header, after `scroll down 100` (verifier r3: rf2's same-cover stop)")
        abx("open", BASE + "/v-d1.html?tag=d1")
        abx("scroll", "down", "100")
        time.sleep(1.5)
        b = probe("d1")
        print(f"  before click: scrollY={b.get('scrollY')} wheels={b.get('x', {}).get('wheels')} "
              f"scrollNoWheel={b.get('x', {}).get('scrollNoWheel')}")
        snap_click("d1", "button", "Pane target")
        report("d1", "target")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"\nrun dir: {RUN}")


if __name__ == "__main__":
    main()
