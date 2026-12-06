"""r2 verifier, #170 rf1: `abx type <ref> <text>` (no --clear) into every field of www/rtl2.html, three fresh pages,
through the real CLI of one tree. Expected: the field's value before typing followed by the text (rrich: the text
lands after the last paragraph, so textContent ends with it). Prints BEFORE (value, computed direction), one RESULT per
field per run, and a SUMMARY tally.
Usage: python3 rtlprobe.py <abx project dir> <label>  (headless Chrome 9351, www/ on 8791, temp profile)."""
import json, os, pathlib, re, subprocess, sys, tempfile, time

TREE, LABEL = sys.argv[1:3]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"v170r2-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": "9351", "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "v170r2"}
URL = "http://127.0.0.1:8791/rtl2.html"
# page id -> (accessible name, role regex, typed text)
FIELDS = {"mixend": ("MixEnd", "textbox", " ok"), "rtlfind": ("RtlFind", "searchbox|textbox", " ok"),
          "rtlmail": ("RtlMail", "textbox", ".uk"), "rtlsite": ("RtlSite", "textbox", "/more"),
          "rtltel": ("RtlTel", "textbox", "89"), "rtlnum": ("RtlNum", "spinbutton", "0"),
          "ltrforced": ("LtrForced", "textbox", " ok"), "rcombo": ("RtlEditCombo", "combobox", " ok"),
          "rrich": ("RtlRich", "textbox", " ok"), "ltrgolf": ("LtrGolf", "textbox", " near me"),
          "rshade": ("RtlShade", "textbox", " ok")}


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}] {p.stdout.splitlines()[0] if p.stdout else p.stderr.strip()}",
          flush=True)
    return p


def dump():
    return json.loads(re.search(r"DUMP(\{.*?\})PMUD", abx("text", "--max", "500000").stdout, re.S)[1])


chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           "--remote-debugging-port=9351", f"--user-data-dir={RUN / 'profile'}",
                           "--window-size=1280,1000", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(HERE / "www"), str(RUN / "p.jsonl"),
                        "8791"])
tally = {k: 0 for k in FIELDS}
try:
    time.sleep(0.5)
    abx("open", URL)
    before = dump()
    for k, b in before.items():
        print(f"BEFORE {k:10} css={b['css']} value={b['value']!r}", flush=True)
    for run in range(1, 4):
        abx("open", URL)
        s = abx("snapshot").stdout
        exits = {}
        for k, (name, role, text) in FIELDS.items():
            m = re.search(rf'^\s*- (?:{role}) "{re.escape(name)}".*\[(e\d+)\]\s*$', s, re.M)
            exits[k] = abx("type", m[1] if m else "e0", text).returncode
        time.sleep(0.3)
        after = dump()
        for k, (name, role, text) in FIELDS.items():
            ok = exits[k] == 0 and after[k]["value"] == before[k]["value"] + text
            tally[k] += ok
            print(f"RESULT {LABEL} run {run} {k:10} {'OK ' if ok else 'BAD'} exit={exits[k]} css={after[k]['css']} "
                  f"value={after[k]['value']!r}", flush=True)
    print(f"SUMMARY {LABEL} appended at the logical end: " + "  ".join(f"{k} {n}/3" for k, n in tally.items()))
finally:
    srv.terminate(); chrome.terminate(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
