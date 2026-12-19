"""Verifier r1 reproduction for #277: run the same abx commands against v277.html with a given abx tree.
usage: python repro_v277.py <abx-root> <www-dir> <cdp-port> <web-port> <file-to-upload>"""
import os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT, WWW, CDP, WEB, DOC = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
SERVER = Path(__file__).resolve().parent / "server.py"
RUN = Path(tempfile.mkdtemp(prefix="v277-"))
LOG = RUN / "probe.jsonl"; LOG.touch()
ENV = dict(os.environ, ABX_PORT=CDP, ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="v277")
BASE = f"http://127.0.0.1:{WEB}"
srv = subprocess.Popen([sys.executable, str(SERVER), str(WWW), str(LOG), WEB, str(RUN / "h.jsonl")])
print(f"abx root {ROOT} (sha {(ROOT / 'SHA').read_text().strip() if (ROOT / 'SHA').exists() else 'worktree HEAD'})", flush=True)

def abx(*a):
    p = subprocess.run(["uv", "run", "-q", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=RUN)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p

def log():  # the page's own main-world event counters, as the snapshot shows them
    s = abx("snapshot").stdout
    ev = re.search(r'StaticText "(EV .*?|none)" \[', s)
    fev = re.search(r'StaticText "(FEV .*?|fnone)" \[', s)
    print("PAGE-LOG:", ev and ev.group(1), "| FRAME-LOG:", fev and fev.group(1), "\n", flush=True)
    return s

try:
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "/index.html", timeout=0.5); break
        except OSError:
            time.sleep(0.1)
    abx("open", BASE + "/v277.html?tag=v277")
    s = log()
    def ref(pat):
        m = re.search(pat + r'.*\[(f?\d*e\d+)\]', s)
        return m.group(1) if m else "e0"
    steps = [
        ("click", ref(r'- button "Continue now"')),       # disabled button with a span child
        ("click", ref(r'- checkbox "Agree terms"')),     # disabled checkbox inside its <label>
        ("click", ref(r'- button "In body"')),           # disabled fieldset
        ("click", ref(r'- button "In legend"')),         # first <legend> of a disabled fieldset: NOT disabled
        ("click", ref(r'- button "Aria Go"')),           # aria-disabled only: must still click
        ("click", ref(r'- option "Beta"')),              # disabled option in a listbox
        ("click", ref(r'- option "Gamma"')),             # option in a disabled optgroup
        ("click", ref(r'- option "Alpha"')),             # enabled option: must click
        ("select", ref(r'- combobox'), "Two"),           # disabled select
        ("type", ref(r'- textbox "Name"'), "x"),         # disabled text field
        ("upload", ref(r'"Doc file"'), DOC),             # disabled file input
        ("click", ref(r'- button "Frame buy"')),         # disabled fieldset inside an iframe
        ("click", ref(r'- button "Far away"')),          # disabled, below the fold: no wheel either
        ("hover", ref(r'- button "Continue now"')),      # hover still reaches a disabled control
    ]
    for cmd, *args in steps:
        print("STEP", cmd, *args, flush=True)
        abx(cmd, *args)
        time.sleep(1.0)
        s2 = log()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
