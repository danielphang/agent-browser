#!/usr/bin/env python3
"""#8 proof: `abx upload` against stealth-check/www/upload.html on a throwaway Chrome, and what the page observed.

    uv run --project abx python stealth-check/t_upload.py [--out DIR]

- Serves stealth-check/www with server.py on 127.0.0.1:8783 (the page POSTs its own measurements to probe.jsonl).
- Starts no Chrome itself: the first `abx open` launches one on port 9339 with a scratch profile (ABX_PACE=0).
- Never touches 9222/9333-9338 or any real profile; kills the Chrome it caused (matched by scratch path) on exit.
- Prints `PASS|FAIL|INFO <check> — detail`; argv, exit code, stdout, stderr of every abx call go to transcript.txt.
"""
import argparse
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

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / "stealth-check"
SCRATCH = Path(os.environ.get("ABX_IT_BASE", Path(tempfile.gettempdir()) / "abx-it"))  # as t_abx.py (#64)
WEB, PORT = 8783, 9339
BASE = f"http://127.0.0.1:{WEB}"
assert PORT not in {9222, 9333, 9334, 9335, 9336, 9337, 9338}

ap = argparse.ArgumentParser()
ap.add_argument("--out")
args = ap.parse_args()

RUN = SCRATCH / time.strftime("upload-%Y%m%d-%H%M%S")
HOME, FILES, LOG, TRANSCRIPT = RUN / "home", RUN / "files", RUN / "probe.jsonl", RUN / "transcript.txt"
for d in (HOME, FILES):
    d.mkdir(parents=True)
LOG.touch()
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
ENV.update(ABX_HOME=str(HOME), ABX_PROFILE=str(RUN / "profile"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_AGENT="up")
RESULTS = []


def abx(*argv):
    cmd = ["uv", "run", "--project", str(ROOT / "abx"), "abx", *argv]
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, env=ENV, timeout=120)
    p.t0, p.t1 = t0, time.time()
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(argv)}\n[exit {p.returncode}] [{p.t1 - t0:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p


def check(name, ok, detail="", gating=True):
    if gating:
        RESULTS.append(bool(ok))
    print(f"{('PASS' if ok else 'FAIL') if gating else 'INFO'} {name} — {detail}", flush=True)


def probe(tag):
    """Latest probe line of the last page load with this tag."""
    ls = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    ls = [l for l in ls if l.get("tag") == tag]
    if not ls:
        return None
    pid = max(ls, key=lambda l: l["wall"])["pid"]
    return max((l for l in ls if l["pid"] == pid), key=lambda l: l["wall"])


def wait_probe(tag, pred, timeout=5.0):
    end = time.time() + timeout
    while not ((pl := probe(tag)) and pred(pl)) and time.time() < end:
        time.sleep(0.25)
    return pl


def ref(snapshot, role, name):
    # a field's value/state may follow the name since #105: `- button "Resume" = "No file chosen" [e9]`
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"(?: [^\n\[]*)? \[(e\d+)\]', snapshot, re.M)
    return m.group(1) if m else None


def front_bundle():
    asn = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    out = subprocess.run(["lsappinfo", "info", "-only", "bundleid", asn], capture_output=True, text=True).stdout
    m = re.search(r'bundleID="([^"]+)"', out)
    return m.group(1) if m else None


def changes(pl, el):
    return [e for e in (pl or {}).get("up") or [] if e["ty"] == "change" and e["el"] == el]


def run_checks():
    resume, second = FILES / "resume.txt", FILES / "notes two.txt"
    resume.write_text("hello-from-abx resume\n")
    second.write_text("second file\n")

    o = abx("open", f"{BASE}/upload.html?tag=up1")
    check("open upload.html", o.returncode == 0, o.stdout.splitlines()[:2])
    s = abx("snapshot")
    r_resume, r_pick, r_noop = ref(s.stdout, "button", "Resume"), ref(s.stdout, "button", "Choose files"), \
        ref(s.stdout, "button", "Does nothing")
    r_hp = ref(s.stdout, "button", "Attachment confirm")
    check("snapshot lists the file input, the chooser button and the decoy", r_resume and r_pick and r_noop,
          dict(resume=r_resume, pick=r_pick, noop=r_noop, honeypot=r_hp))
    resume_line = next((l.strip() for l in s.stdout.splitlines() if 'button "Resume"' in l), None)
    check("snapshot: how a file input is listed", True, resume_line, gating=False)

    # 1. a plain <input type=file>: the page gets the file, after a trusted click on that input
    front0 = front_bundle()
    u = abx("upload", r_resume, str(resume))
    front1 = front_bundle()
    check("upload <input type=file>: exit 0, `uploaded: resume.txt`", u.returncode == 0 and
          "uploaded: resume.txt" in u.stdout, u.stdout.strip().splitlines())
    pl = wait_probe("up1", lambda p: changes(p, "plain"))
    ch = changes(pl, "plain")
    got = ch[0]["files"] if ch else []
    check("page received the file (name, size, contents)", len(ch) == 1 and got == [
        {"name": "resume.txt", "size": resume.stat().st_size, "type": "text/plain", "text": resume.read_text()}], got)
    ev = [(e["ty"], e["tr"]) for e in (pl or {}).get("up") or []]
    check("page saw trusted click -> input -> change on the input, all isTrusted", ev == [
        ("click", True), ("input", True), ("change", True)], ev)
    c = ch[0] if ch else {}
    check("change follows a mousedown on that input", c.get("downEl") == "plain" and c.get("sinceDown") is not None
          and c["sinceDown"] >= 1000, f"downEl={c.get('downEl')} sinceDown={c.get('sinceDown')}ms act={c.get('act')}")
    clicks = (pl or {}).get("x", {}).get("clicks", [])
    check("the click was a human click (>=10 moves, buttons==1)", clicks and clicks[-1]["moves"] >= 10 and
          clicks[-1]["buttons"] == 1 and clicks[-1]["el"] == "plain", clicks[-1:])
    check("probe: webdriver false, no cdpNow/cdpEver, no untrusted input, no automation globals", pl and
          pl["webdriver"] is False and not pl["cdpNow"] and not pl["cdpEver"] and not pl["untrustedInput"] and
          not pl["globals"], pl and {k: pl[k] for k in ("webdriver", "cdpNow", "cdpEver", "untrustedInput", "globals")})
    blur = [f for f in (pl or {}).get("x", {}).get("focusLog", []) if u.t0 * 1000 <= f["wall"] <= u.t1 * 1000]
    check("window focus/blur during upload (a native dialog would blur the page; intercepted, none)", True, blur,
          gating=False)
    if front0 == "com.apple.loginwindow":
        check("focus: frontmost app unchanged by upload", True, "NOT EXERCISED: screen locked", gating=False)
    else:
        check("focus: frontmost app unchanged by upload", front1 == front0, f"before={front0} after={front1}")
    shot = RUN / "after-upload.png"
    abx("screenshot", str(shot))

    # 2. a styled button that calls hiddenInput.click(): Chrome names the hidden input; two files
    abx("open", f"{BASE}/upload.html?tag=up2")
    s = abx("snapshot")
    u = abx("upload", ref(s.stdout, "button", "Choose files") or "e0", str(resume), str(second))
    check("upload via a button that opens a hidden multiple input: exit 0, both names", u.returncode == 0 and
          "uploaded: resume.txt, notes two.txt" in u.stdout, u.stdout.strip().splitlines())
    pl = wait_probe("up2", lambda p: changes(p, "hidden-file"))
    ch = changes(pl, "hidden-file")
    check("page received both files in the hidden input", ch and [f["name"] for f in ch[0]["files"]] ==
          ["resume.txt", "notes two.txt"], ch and ch[0]["files"])
    check("button flow: the page's own input.click() is untrusted (as for a person); change trusted", True,
          [(e["ty"], e["el"], e["tr"]) for e in (pl or {}).get("up") or []], gating=False)

    # 3. refusals
    abx("open", f"{BASE}/upload.html?tag=up3")
    s = abx("snapshot")
    r_resume, r_noop = ref(s.stdout, "button", "Resume"), ref(s.stdout, "button", "Does nothing")
    r_hp = ref(s.stdout, "button", "Attachment confirm")
    t = abx("upload", r_resume, str(resume), str(second))
    check("two files into a single-file input: exit 1, `takes one file`", t.returncode == 1 and
          "takes one file" in t.stdout, t.stdout.strip().splitlines()[:1])
    n = abx("upload", r_noop, str(resume))
    check("ref that opens no chooser: exit 1, `no file chooser opened`", n.returncode == 1 and
          "no file chooser opened" in n.stdout, n.stdout.strip().splitlines()[:1])
    if r_hp:
        h = abx("upload", r_hp, str(resume))
        check("off-screen honeypot file input refused (not clickable)", h.returncode == 1 and
              "not clickable" in h.stdout, h.stdout.strip().splitlines()[:1])
    d = abx("upload", ref(s.stdout, "button", "Folder") or "e0", str(resume))
    check("folder (webkitdirectory) input: exit 1, `takes a folder`, no false `uploaded:`", d.returncode == 1 and
          "takes a folder" in d.stdout and "uploaded:" not in d.stdout, d.stdout.strip().splitlines()[:1])
    m = abx("upload", r_resume, str(FILES / "missing.pdf"))
    check("missing file: usage error exit 2", m.returncode == 2 and "no such file" in m.stderr, m.stderr.strip()[-80:])
    pl = wait_probe("up3", lambda p: p.get("up") is not None)
    check("refusals delivered no file to the page", not changes(pl, "plain") and not changes(pl, "hp-file") and
          not changes(pl, "dir"),
          (pl or {}).get("up"))

    # 4. after the upload commands, an ordinary command still works (interception and Page domain left off)
    k = abx("click", r_noop)
    check("a later click works normally", k.returncode == 0, k.stdout.strip().splitlines()[-1:])

    # 5. a transparent <input type=file> laid over a styled button: a person clicking the button hits the input
    for tag, name in (("up4", "Upload photo"), ("up5", "Photo overlay")):
        abx("open", f"{BASE}/upload.html?tag={tag}")
        s = abx("snapshot")
        u = abx("upload", ref(s.stdout, "button", name) or "e0", str(resume))
        check(f"opacity:0 input over a button, ref {name!r}: exit 0, `uploaded: resume.txt`", u.returncode == 0 and
              "uploaded: resume.txt" in u.stdout, u.stdout.strip().splitlines()[:1])
        pl = wait_probe(tag, lambda p: changes(p, "overlay"))
        ev = [(e["ty"], e["el"], e["tr"]) for e in (pl or {}).get("up") or []]
        check(f"overlay ({name}): trusted click -> input -> change on the overlay input with the file", ev == [
            ("click", "overlay", True), ("input", "overlay", True), ("change", "overlay", True)] and
            [f["name"] for f in changes(pl, "overlay")[0]["files"]] == ["resume.txt"], ev)

    # 6. c2: a file input under another transparent one is covered (V3-1); one in a transparent section is hidden
    #    (V3-2); neither gets the file
    abx("open", f"{BASE}/upload.html?tag=up6")
    s = abx("snapshot")
    e = abx("upload", ref(s.stdout, "button", "Target visible") or "e0", str(resume))
    check("file input with a transparent file input over it: exit 1 `not clickable (covered`, no `uploaded:`",
          e.returncode == 1 and "not clickable (covered" in e.stdout and "uploaded:" not in e.stdout,
          e.stdout.strip().splitlines()[:1])
    g = abx("upload", ref(s.stdout, "button", "Ghost section") or "e0", str(resume))
    check("file input inside an opacity:0 section: exit 1 `not clickable (hidden)`, as `click` refuses it",
          g.returncode == 1 and "not clickable (hidden)" in g.stdout, g.stdout.strip().splitlines()[:1])
    pl = wait_probe("up6", lambda p: p.get("up") is not None)
    check("neither the covered input, its cover nor the hidden one received a file or a click", not [
        x for x in (pl or {}).get("up") or [] if x["el"] in ("target", "decoy", "ghost")], (pl or {}).get("up"))

    # 7. c2: a dialog the page opens after the files land is still answered (Page stays enabled, #11)
    abx("open", f"{BASE}/upload.html?tag=up7")
    s = abx("snapshot")
    a = abx("upload", ref(s.stdout, "button", "Receipt") or "e0", str(resume))
    check("change handler alerts 300 ms later: exit 0, `uploaded:` and `dialog: alert \"Receipt received\"`",
          a.returncode == 0 and "uploaded: resume.txt" in a.stdout and 'dialog: alert "Receipt received"' in a.stdout,
          a.stdout.strip().splitlines())
    k = abx("snapshot")
    check("the page answers after that upload (no dialog left open)", k.returncode == 0, k.stdout.splitlines()[:1])

    # 8. #8 R1-2: a label (by its text ref) under a transparent file input that is not its own: refused as covered,
    #    no `uploaded:`, neither input gets a file
    abx("open", f"{BASE}/upload.html?tag=up8")
    s = abx("snapshot")
    lab = abx("upload", ref(s.stdout, "StaticText", "Cover letter") or "e0", str(resume))
    check("label text ref under a foreign transparent file input: exit 1 `not clickable (covered`, no `uploaded:`",
          lab.returncode == 1 and "not clickable (covered" in lab.stdout and "uploaded:" not in lab.stdout,
          lab.stdout.strip().splitlines()[:1])
    pl = wait_probe("up8", lambda p: p.get("up") is not None)
    check("neither the label's own input nor the foreign one received a file or a click", not [
        x for x in (pl or {}).get("up") or [] if x["el"] in ("own", "decoy2")], (pl or {}).get("up"))


def main():
    srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(SC / "www"), str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/upload.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        run_checks()
    finally:
        for sig in ("-TERM", "-9"):
            subprocess.run(["pkill", sig, "-f", f"user-data-dir={RUN}"], capture_output=True)
            time.sleep(1)
        srv.terminate()
        if args.out:
            Path(args.out).mkdir(parents=True, exist_ok=True)
            for f in ("transcript.txt", "probe.jsonl", "after-upload.png"):
                if (RUN / f).exists():
                    shutil.copy(RUN / f, Path(args.out) / f)
    print(f"{sum(RESULTS)}/{len(RESULTS)} passed; run dir {RUN}")
    return 0 if RESULTS and all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
