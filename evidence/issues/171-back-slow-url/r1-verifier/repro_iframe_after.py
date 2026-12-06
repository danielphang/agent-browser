"""#171 verifier r1, path D follow-up: where is the tab 6 s after the `back` that printed the page it left?
Usage: python3 repro_iframe_after.py <abx project dir> <label> <out.jsonl>. Runs repro_iframe.py's harness with one
scenario (iframe beforeunload 1500 ms, 2 runs) and an `abx snapshot` 6 s after `back`."""
import sys
src = open(__file__.replace("repro_iframe_after.py", "repro_iframe.py")).read()
src = src.replace("for ms in (0, 1500, 3000):", "for ms in (1500,):").replace("range(1, 4)", "range(1, 3)").replace(
    "extra=beacons)", "extra=lambda: {**beacons(), 'snapshot_6s_after_back': (time.sleep(6), abx('snapshot')[0].stdout.splitlines()[:2])[1]})")
exec(compile(src.replace('__file__.replace("repro_iframe.py", "repro_v.py")', '__file__.replace("repro_iframe_after.py", "repro_v.py")'), "repro_iframe.py", "exec"))
