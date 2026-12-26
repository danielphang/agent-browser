"""#456 review: a second SIGTERM that lands during main()'s finally. Harness module loaded as test_it_run.py does;
run_checks replaced by a stand-in Chrome (own session, --user-data-dir=<profile> on its command line, ignores SIGTERM
so only the finally's `pkill -9` removes it) and a sleep. usage: double_term.py <harness> <out dir> <n signals>"""
import importlib.util, os, signal, socket, subprocess, sys, time
harness, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
CHROME = ("import signal, socket, sys, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
          "s = socket.create_server(('127.0.0.1', int(sys.argv[1]))); time.sleep(30)")
DRIVER = f"""
import importlib.util, subprocess, sys, time
harness = sys.argv[1]
sys.argv = [harness, "--out", sys.argv[2]]
spec = importlib.util.spec_from_file_location("t_abx", harness)
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
t.chrome.frontmost = lambda: (None, None)
def run_checks():
    subprocess.Popen([sys.executable, "-c", {CHROME!r}, str(t.CDP_PORT), f"--user-data-dir={{t.PROFILE}}"], start_new_session=True)
    while not t.port_open(t.CDP_PORT):
        time.sleep(0.05)
    print("ready", flush=True)
    time.sleep(30)
t.run_checks = run_checks
sys.exit(t.main())
"""
def listening(p):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", p)) == 0
p = subprocess.Popen([sys.executable, "-c", DRIVER, harness, out], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
assert p.stdout.readline() .strip() == "INFO frontmost before launch: pid=None bundle=None"
assert p.stdout.readline().strip() == "ready"
cdp = int(os.environ["ABX_IT_CDP_PORT"])
print(f"signals={n} cdp listening before: {listening(cdp)}")
p.send_signal(signal.SIGTERM)
for _ in range(n - 1):
    time.sleep(float(os.environ.get("GAP", "0.3")))  # inside the finally's time.sleep(1)
    p.send_signal(signal.SIGTERM)
rc = p.wait(20)
time.sleep(1)
print(f"exit={rc}")
print(f"cdp {cdp} listening after: {listening(cdp)}")
print("processes with the scratch folder after:", subprocess.run(["pgrep", "-fl", os.environ["ABX_IT_BASE"]], capture_output=True, text=True).stdout.strip() or "none")
subprocess.run(["pkill", "-9", "-f", os.environ["ABX_IT_BASE"]])
print("harness output after the signal (read after the stand-in is gone):", repr(p.stdout.read()[-600:]))
print(f"--out files: {sorted(os.listdir(out)) if os.path.isdir(out) else 'none'}")
subprocess.run(["pkill", "-9", "-f", os.environ["ABX_IT_BASE"]])
