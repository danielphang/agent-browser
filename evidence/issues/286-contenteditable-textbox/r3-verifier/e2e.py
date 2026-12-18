"""Verifier r3 (copy of r2-verifier/e2e.py, ports 9397/8847) (#286): the same reproduction with the real `abx` CLI on main and on the branch, local pages only, in a
throwaway Chrome. Covers the issue's Done-when (fields.html editors get a textbox line, `type` lands, next snapshot
shows it), V1 (long editor keeps its text, --find reaches it), V2 (no nested textbox for a focusable child), and the
fix wave's own diff (a long textarea's text now listed; --find now reads values).

usage: python3 e2e.py <label> <abx project dir> <www dir> <out dir>
Port 9393, fresh temp profile and ABX_HOME; static server 127.0.0.1:8843. Never 9222/9333-9335, never ~/.agent-chrome.
Every command's argv, exit code, stdout and stderr go to <out>/<label>-transcript.txt; the lines that matter to
<out>/<label>-summary.json."""
import functools, http.server, json, os, re, subprocess, sys, tempfile, threading, time
from pathlib import Path

label, project, www, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
PORT, WEB = 9397, 8847
BASE = f"http://127.0.0.1:{WEB}"
run = Path(tempfile.mkdtemp(prefix=f"abx-r3v-286-{label}-"))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"),
           ABX_PACE="0", ABX_AGENT="r3v-286")
log = open(out / f"{label}-transcript.txt", "w")
summary = {}


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    log.write(f"$ abx {' '.join(a)}\nexit {p.returncode}\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n\n")
    log.flush()
    return p


def body(p):
    return p.stdout.splitlines()[2:]


def ref(lines, pat):
    for ln in lines:
        if re.search(pat, ln):
            return ln.rsplit("[", 1)[1].split("]")[0]
    return None


h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=www)
h.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    # Done-when 1 and 2: fields.html's three role-less editors.
    abx("open", BASE + "/fields.html")
    s = body(abx("snapshot"))
    summary["fields textbox lines"] = [ln.strip() for ln in s if 'textbox ""' in ln or "Rich Text Area" in ln
                                       or "iframe" in ln]
    refs = [ln.rsplit("[", 1)[1].split("]")[0] for ln in s if re.search(r'- textbox "(Rich Text Area)?"', ln)]
    summary["fields editor refs"] = refs
    for r in refs:
        t = abx("type", r, " hello")
        summary[f"fields type {r}"] = [t.returncode, (t.stdout + t.stderr).strip().splitlines()[:1]]
    s2 = body(abx("snapshot"))
    summary["fields after type"] = [ln.strip() for ln in s2 if any(f"[{r}]" in ln for r in refs)]
    if not refs:  # main: the only handle on the filled box is its StaticText line
        st = ref(s, r'StaticText "has text"')
        t = abx("type", st, "x") if st else None
        summary["fields type StaticText ref"] = [st, t and t.returncode, t and (t.stdout + t.stderr).strip()]
    summary["fields --find 'has text'"] = body(abx("snapshot", "--find", "has text"))

    # V1: long editors keep their text; --find reaches it.
    abx("open", BASE + "/rte-long.html")
    summary["rte-long snapshot"] = body(abx("snapshot"))
    summary["rte-long --find 'closed on public'"] = body(abx("snapshot", "--find", "closed on public"))
    abx("open", BASE + "/long.html")
    summary["long snapshot"] = body(abx("snapshot"))
    for w in ("zebra", "walrus", "heron", "otter", "secretword"):
        summary[f"long --find {w}"] = body(abx("snapshot", "--find", w))
    abx("open", BASE + "/edges.html")
    summary["edges --find zebra"] = body(abx("snapshot", "--find", "zebra"))

    # V2: a focusable child inside an editor is part of it.
    abx("open", BASE + "/nested.html")
    s = body(abx("snapshot"))
    summary["nested snapshot"] = s
    summary["nested indented textbox lines (V2: expect none)"] = [ln for ln in s if re.match(r"\s+- textbox", ln)]
    r = ref(s, r'textbox "" = "tab child"')
    if r:
        t = abx("type", r, " Q")
        summary[f"nested type {r} ' Q'"] = [t.returncode, (t.stdout + t.stderr).strip().splitlines()[:1]]
        summary["nested text after type"] = [ln for ln in abx("text").stdout.splitlines() if "tab child" in ln]

    # Fix wave's own diff: a textarea holding a long article source, then the form's buttons.
    abx("open", BASE + "/bigtextarea.html")
    p = abx("snapshot")
    s = body(p)
    summary["bigtextarea snapshot: lines, chars"] = [len(s), len(p.stdout)]
    summary["bigtextarea snapshot: first 3 and last 3 lines"] = s[:3] + ["..."] + s[-3:]
    summary["bigtextarea snapshot lists 'Publish changes'"] = any("Publish changes" in ln for ln in s)
    summary["bigtextarea --find publish"] = body(abx("snapshot", "--find", "publish"))
    # --find reads values: does it now match links by URL, or anything it should not?
    abx("open", BASE + "/links.html")
    for w in ("walrus", "zebra", "san jose", "has text", "example"):
        summary[f"links --find {w}"] = body(abx("snapshot", "--find", w))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    (out / f"{label}-summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(json.dumps(summary, indent=1, ensure_ascii=False))
