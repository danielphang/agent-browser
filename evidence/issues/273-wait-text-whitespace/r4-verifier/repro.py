"""#273 r4 verifier repro (c2-coder/repro.py, own ports 9341/8781, plus edge cases in a frame and line breaks at an edge): one throwaway Chrome, local pages only. For each page: open, snapshot, text, then
`wait --text` on every name `snapshot` printed and every line `text` printed (copied programmatically, raw), plus
hand-written cases. Prints each command's raw output and ends with one JSON line per wait: {page, src, text, exit, secs}.
usage: python repro.py <abx project dir> <www dir> <scratch dir> <label>"""
import contextlib, json, os, re, shutil, signal, subprocess, sys, time
from pathlib import Path

ABX, WWW, SCRATCH, LABEL = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
CDP_PORT, WEB_PORT = 9341, 8781
run = SCRATCH / f"run-{LABEL}-{time.strftime('%H%M%S')}"
profile, home = run / "profile", run / "home"
for d in (profile, home):
    d.mkdir(parents=True)
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(profile), ABX_HOME=str(home), ABX_PACE="0",
           ABX_AGENT="verifier273r4")
srv = subprocess.Popen([sys.executable, str(ABX.parent / "stealth-check/server.py"), str(WWW), str(run / "probe.jsonl"),
                        str(WEB_PORT)])
time.sleep(0.5)
results = []


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=env, capture_output=True, text=True)
    secs = time.time() - t0
    print(f"$ abx {' '.join(map(repr, a))}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
          f"--- stderr\n{p.stderr}", flush=True)
    return p, secs


def page(name, extra):
    base = f"http://127.0.0.1:{WEB_PORT}/{name}"
    abx("open", base)
    snap, _ = abx("snapshot")
    txt, _ = abx("text")
    print("text repr:", repr(txt.stdout), flush=True)
    names = re.findall(r'^\s*- \S+ "(.*)" \[', snap.stdout, re.M)
    lines = [l for l in txt.stdout.splitlines()[1:] if l.strip() and not l.startswith(("- ", "warning"))]
    cases = [("snapshot", n) for n in names] + [("text", l) for l in lines] + extra
    for src, s in cases:
        p, secs = abx("wait", "--text", s, "--timeout", "3")
        results.append({"page": name, "src": src, "text": s, "exit": p.returncode, "secs": round(secs, 2)})


try:
    print("label:", LABEL, "abx project:", ABX, flush=True)
    page("spaces.html", [("hand", "7:05 AM $45"), ("hand", "Price: $45"), ("hand-negative", "Price: $46"),
                         ("hand-padded", "\t Price: $45 \u00a0"), ("edge-negative", "$4 "), ("edge-negative", " 45"),
                         ("edge", "$45 "), ("edge", "Book now "), ("edge", " Price: $45 ")])
    page("edges.html", [("hand-cross-block", "spots Book"), ("hand-frame", "Seat 12A"),
                        ("hand-negative", "Seat 12B"), ("hand-blank", "   "), ("edge-frame", " Seat 12A "),
                        ("edge-frame-negative", "Seat 12 "), ("edge-frame-negative", " eat 12A")])
    page("literal.html", [("hand-padded", "  Say \"hi\" \\ back \n"), ("hand-specials", "a+b*c (x) $1"),
                          ("hand-u2028-as-space", "Line sep"), ("hand-bom-padded", "\ufeffLead bom"),
                          ("hand-negative", "Say 'hi'")])
    page("spots.html", [("edge-negative", " 4 spots"), ("edge-negative", "Total: $45 "), ("edge-negative", "$4 "),
                        ("edge-negative", " 45"), ("edge", "$45 "), ("edge", " 14 spots"), ("edge", "Total: $450 "),
                        ("edge", "Book now "), ("edge-newline", "\n14 spots"),
                        ("edge-newline-negative", "\n4 spots"), ("edge-blank", " ")])
finally:
    srv.terminate()
    pids = subprocess.run(["pgrep", "-f", "--", f"user-data-dir={profile}"], capture_output=True, text=True).stdout
    for pid in pids.split():
        with contextlib.suppress(ProcessLookupError):
            os.kill(int(pid), signal.SIGTERM)
    time.sleep(1.5)
    left = subprocess.run(["pgrep", "-f", "--", f"user-data-dir={profile}"], capture_output=True, text=True).stdout
    print(f"cleanup: killed {pids.split()}, left {left.split()}", flush=True)
    shutil.rmtree(profile, ignore_errors=True)
    print("RESULTS")
    for r in results:
        print(json.dumps(r, ensure_ascii=True))
