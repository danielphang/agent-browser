"""#311 rf1 coder: what an <input>'s value and validity.badInput are after `abx type`, read from the abx world.
usage (from the worktree root): uv run --project abx python <this> <abx project dir>
Throwaway Chrome on CDP 9345, stealth-check/server.py on 8789 serving probe/www. No real site. For each case: open
v311.html, snapshot --all, then in-process `abx type <ref> <text> [flags]` followed by one read of
[value, validity.badInput] on the field."""
import asyncio, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ABX = Path(sys.argv[1])
sys.path.insert(0, str(ABX))
from abx import cli  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RUN = Path(tempfile.mkdtemp(prefix="p311-bad-"))
shutil.copytree(HERE / "www", RUN / "www")
ENV = dict(os.environ, ABX_PORT="9345", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="p311")
CASES = [("Vdate", "02/31/2029", ["--clear"]), ("Vdate", "02/28/2029", ["--clear"]),
         ("Vempty", "02/16/2029 10:30", []), ("Vempty", "02/16/2029 10:30 AM", []), ("Vtime", "", ["--clear"])]
READ = "function () { return [this.value, this.validity.badInput]; }"


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


async def typed_then_read(argv):
    run = cli.Run(cli.parser().parse_args(argv), ENV)
    out = await run.main()
    ref = run.args.ref
    el = await run.ref_tab(ref)
    got = await el.call(ref.node, READ)
    await run.close()
    return out, got


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(RUN / "www"), os.devnull, "8789"])
try:
    time.sleep(0.5)
    for name, text, flags in CASES:
        abx("open", "http://127.0.0.1:8789/v311.html")
        s = abx("snapshot", "--all")
        m = re.search(rf'- \w+ "{name}".*\[(\w+)\]\s*$', s.stdout, re.M)
        print(f"$ type {m[1]} {text!r} {' '.join(flags)} -> [value, badInput]")
        print(asyncio.run(typed_then_read(["type", m[1], text, *flags])), flush=True)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
