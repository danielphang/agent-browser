# Repro for R2-1: open on apex domain lands (redirect) on www, which answers 429.
# check_status (cli.py) calls Pacer.response(landed_domain) only; the act domain is not held.
import sys, tempfile, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / "abx"))
from abx import pace
t = [1000.0]
p = pace.Pacer(pathlib.Path(tempfile.mkdtemp()) / "pacing.json", clock=lambda: t[0], sleep=lambda s: None)
# what act() does for `abx open https://example.com` -> redirect -> https://www.example.com (429)
p.before("example.com")
p.after("open", "example.com", "www.example.com")   # act(): pacer.after(kind, self.domain, landed)
w = p.response("www.example.com", 429)              # check_status: domain = domain_of(landed url)
print(f"backoff wait on www.example.com: {w:.0f}s")
t[0] += 15                                          # agent re-runs `abx open https://example.com` 15 s later
print(f"hold left on example.com (act domain of the retry): {max(0, p.next_allowed('example.com') - t[0]):.0f}s")
print(f"hold left on www.example.com: {max(0, p.next_allowed('www.example.com') - t[0]):.0f}s")
print("=> the retry's before('example.com') waits only the normal gap; Chrome then follows the redirect to www early")
