"""#170 V1: `abx type <ref> " abc"` into one-line fields of every direction source on www/dir.html, three fresh
pages, through the real CLI of <tree>. Prints each field's `:dir(rtl)`, computed CSS `direction` and `unicode-bidi`
before typing (BEFORE rows) and after it with the value (RESULT rows).
Usage: python3 dirprobe.py <abx project dir> (headless Chrome 9349, www on 8789, temp profile)."""
import json, os, pathlib, re, subprocess, sys, tempfile, time

TREE = sys.argv[1]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUN = pathlib.Path(tempfile.mkdtemp(prefix="c170-dir-"))
ENV = {**os.environ, "ABX_PORT": "9349", "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "c170"}
FIELDS = {"rtlattr": "RtlAttr", "rtlcss": "RtlCss", "rtlpage": "RtlPage", "autoheb": "AutoHeb",
          "autolatin": "AutoLatin", "ltrheb": "LtrHeb", "plain": "Plain", "automixed": "AutoMixed", "autodigits": "AutoDigits",
          "rtlcombo": "RtlCombo", "rtlarea": "RtlArea"}
TYPED = " abc"


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}] {p.stdout.splitlines()[0] if p.stdout else p.stderr.strip()}",
          flush=True)
    return p


chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           "--remote-debugging-port=9349", f"--user-data-dir={RUN / 'profile'}", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(HERE / "www"), str(RUN / "p.jsonl"),
                        "8789"])
tally = {k: 0 for k in FIELDS}
try:
    time.sleep(0.5)
    abx("open", "http://127.0.0.1:8789/dir.html")
    before = json.loads(re.search(r"DUMP(\{.*?\})PMUD", abx("text", "--max", "500000").stdout, re.S)[1])
    for k, b in before.items():
        print(f"BEFORE {k:10} :dir(rtl)={b['dirRtl']!s:5} css={b['css']} unicode-bidi={b['bidi']} value={b['value']!r}",
              flush=True)
    for run in range(1, 4):
        abx("open", "http://127.0.0.1:8789/dir.html")
        s = abx("snapshot").stdout
        for name in FIELDS.values():
            m = re.search(rf'^\s*- (?:textbox|combobox) "{name}".*\[(e\d+)\]\s*$', s, re.M)
            abx("type", m[1] if m else "e0", TYPED)
        time.sleep(0.3)
        after = json.loads(re.search(r"DUMP(\{.*?\})PMUD", abx("text", "--max", "500000").stdout, re.S)[1])
        for k in FIELDS:
            want = before[k]["value"] + TYPED
            ok = after[k]["value"] == want
            tally[k] += ok
            print(f"RESULT run {run} {k:10} {'OK ' if ok else 'BAD'} :dir(rtl)={after[k]['dirRtl']!s:5} "
                  f"css={after[k]['css']} unicode-bidi={after[k]['bidi']} value={after[k]['value']!r}", flush=True)
    print("SUMMARY appended at the logical end: " + "  ".join(f"{k} {n}/3" for k, n in tally.items()))
finally:
    srv.terminate(); chrome.terminate(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
