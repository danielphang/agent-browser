"""#351 verifier proof: the issue's Done-when, end to end on local pages, with one abx code tree (main's or the
branch's). Each of 3 runs uses a fresh throwaway Chrome profile and ABX_HOME. Prints every command, its exit code and
output, the GETs the probe server saw after each `forward`, and the CDP methods each traced command sent.
usage: proof.py <abx project dir> <label> <cdp port> <web port> <scratch dir>"""
import json, os, re, subprocess, sys, time
from pathlib import Path

ABX, LABEL, CDP_PORT, WEB, S = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), Path(sys.argv[5])
WWW = Path(__file__).resolve().parents[4] / "stealth-check"
TRACER = Path(__file__).resolve().parent / "trace_abx.py"
BASE = f"http://127.0.0.1:{WEB}"
S.mkdir(parents=True, exist_ok=True)
HDR, PROBE, TRACE = S / "headers.jsonl", S / "probe.jsonl", S / "trace.jsonl"
srv = subprocess.Popen([sys.executable, str(WWW / "server.py"), str(WWW / "www"), str(PROBE), str(WEB), str(HDR)])
summary = []


def gets():
    return HDR.read_text().splitlines() if HDR.exists() else []


def abx(env, *a, trace=False):
    cmd = ["uv", "run", "--project", str(ABX)] + (["python", str(TRACER)] if trace else ["abx"]) + list(a)
    t0 = time.time()
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=180)
    print(f"$ abx {' '.join(a)}{'   [traced]' if trace else ''}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n"
          f"{p.stdout}{p.stderr[-400:] if p.returncode else ''}", flush=True)
    if trace:
        print("cdp methods sent:", [m for m, _ in json.loads(TRACE.read_text().splitlines()[-1])["methods"]], flush=True)
    return p


def ref(out, role, name):
    m = re.search(rf'{role} "{re.escape(name)}" \[(\w+)\]', out)
    return m[1] if m else "e0"


def last(p):
    return p.stdout.strip().splitlines()[-1:] or [""]


try:
    time.sleep(1)
    for i in range(3):
        R = S / f"run{i}"
        env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(R / "profile"), ABX_HOME=str(R / "home"),
                   ABX_PACE="0", ABX_AGENT="v", ABX_TRACE=str(TRACE))
        tag = f"{LABEL}{i}"
        print(f"\n===== {LABEL} run {i} (fresh profile {R.name}/profile) =====", flush=True)
        abx(env, "open", f"{BASE}/hist-a.html?tag={tag}")
        abx(env, "click", ref(abx(env, "snapshot").stdout, "link", "Next: History B"))
        abx(env, "click", ref(abx(env, "snapshot").stdout, "link", "Next: History C"))
        b = abx(env, "back")
        n0 = len(gets())
        f = abx(env, "forward", trace=True)
        fget = [json.loads(l)["path"] for l in gets()[n0:]]
        print("GETs during forward:", fget)
        t = abx(env, "text")
        nav = re.findall(r"navigation type: .*", t.stdout)
        n0 = len(gets())
        f2 = abx(env, "forward", trace=True)
        time.sleep(1.5)
        f2get = [json.loads(l)["path"] for l in gets()[n0:]]
        print("GETs during forward at the newest entry (+1.5 s):", f2get)
        t2 = abx(env, "text")
        # back regression: two backs to hist-a, a third with no previous page; then two forwards to hist-c
        bb = [abx(env, "back") for _ in range(3)]
        ff = [abx(env, "forward") for _ in range(2)]
        t3 = abx(env, "text")
        summary.append({
            "run": i, "back": last(b), "forward": [f.returncode] + last(f), "forward_GETs": fget, "nav": nav,
            "forward_at_newest": [f2.returncode, f2.stdout.splitlines()[:1]], "newest_GETs": f2get,
            "text_after_newest": t2.stdout.splitlines()[1:2],
            "back_x3": [[x.returncode] + last(x) for x in bb], "forward_x2": [[x.returncode] + last(x) for x in ff],
            "nav_after_forward_x2": re.findall(r"navigation type: .*", t3.stdout)})
        if i == 2:
            print(f"\n===== {LABEL}: same-document entry, and a page that asks before leaving =====", flush=True)
            abx(env, "open", f"{BASE}/hist-a.html?tag={tag}sd")
            abx(env, "click", ref(abx(env, "snapshot").stdout, "link", "Next: History B"))
            abx(env, "open", f"{BASE}/hist-b.html?tag={tag}sd#second")  # same document: a fragment entry
            sb, sf = abx(env, "back"), abx(env, "forward")
            abx(env, "open", f"{BASE}/leaveguard.html")
            abx(env, "open", f"{BASE}/page2.html")
            lb = abx(env, "back")
            abx(env, "click", ref(abx(env, "snapshot").stdout, "button", "Arm"))
            lf = abx(env, "forward")
            ls = abx(env, "snapshot")
            la = abx(env, "forward", "--dialog", "accept")
            summary.append({"same_doc_back": [sb.returncode] + last(sb), "same_doc_forward": [sf.returncode] + last(sf),
                            "guard_back": [lb.returncode] + last(lb), "guard_forward": [lf.returncode, lf.stdout.splitlines()[:1]],
                            "guard_after": ls.stdout.splitlines()[1:2], "guard_accept": [la.returncode] + last(la)})
        subprocess.run(["pkill", "-f", f"user-data-dir={R / 'profile'}"])
        time.sleep(1)
finally:
    srv.terminate()
    print("\nSUMMARY " + LABEL)
    for s in summary:
        print(json.dumps(s))
