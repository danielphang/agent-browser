"""#171 verifier r1, path D: the page being left (bunextfr.html) is responsive, but a cross-site iframe in it has a
beforeunload that holds the frame's own process N ms. Chrome waits for every frame's beforeunload before it starts the
navigation, so the main frame stays readable, calm and `complete` during that time: can settle stop on it?
Usage: python3 repro_iframe.py <abx project dir> <label> <out.jsonl>. Same harness as repro_v.py (exec'd prefix)."""
import sys
exec(compile(open(__file__.replace("repro_iframe.py", "repro_v.py")).read().split("www = RUN")[0], "repro_v.py", "exec"))
www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
for extra in (HERE / "www-extra").glob("*"):
    shutil.copy(extra, www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(POSTLOG),
                        str(WEB), str(HDRLOG)])
try:
    time.sleep(1)
    for i in range(1, 4):
        for ms in (0, 1500, 3000):
            scenario(f"D: slow no-store S; page being left is free, its cross-site iframe's beforeunload holds {ms} ms",
                     f"{BASE}/back.html?nostore&fr={ms}&vrun={i}", i, second=f"{BASE}/bunextfr.html?bu={ms}&vrun={i}",
                     extra=beacons)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
