"""#171: which local page does Chrome fetch again on `back` (not restored from the back/forward cache)?

Usage: python3 bfcache_probe.py <abx project dir> <out.txt>
Same setup as repro.py (throwaway Chrome on 9346, server.py on 8786 with a GET log). For each back.html variant:
open it, click "Next page" (back.html?next, a calm page that sets a cookie), back; print the server's GET count for the variant (2 = fetched again) and the back's
url= line (its title says "(restored)" when pageshow.persisted, i.e. a back/forward-cache restore)."""
import importlib.util
import pathlib
import sys

sys.argv = [sys.argv[0], sys.argv[1], "probe", sys.argv[2] + ".jsonl"]
src = pathlib.Path(__file__).with_name("repro.py").read_text()
src = src[:src.index("srv = subprocess.Popen")]
exec(compile(src, "repro.py", "exec"))

srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                        str(RUN / "probe.jsonl"), str(WEB), str(HDRLOG)])
try:
    time.sleep(1)
    for q in ("nostore&v=plain", "nostore&v=ws", "v=plain-no-nostore"):
        scenario(f"variant {q}", q, "Next page", 1)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
