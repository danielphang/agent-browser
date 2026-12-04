"""Two-agent repro (verifier 04-verify-r1 §3/§3b): agent a clicks (settle >= 1.5 s) while a fresh agent opens a slow page.
a must not adopt the fresh agent's window. Scratch Chrome on 9337."""
import json, os, re, subprocess, threading, time
SP = os.path.dirname(os.path.abspath(__file__))
HOME = SP + "/r2smoke/home"
B = "http://127.0.0.1:8790/"
def abx(agent, *a):
    env = dict(os.environ, ABX_PORT="9337", ABX_PROFILE=SP + "/r2smoke/profile", ABX_HOME=HOME, ABX_AGENT=agent, ABX_PACE="0")
    p = subprocess.run(["uv", "run", "--project", "/Users/dphang/dev/agent-browser/abx", "abx", *a], env=env, capture_output=True, text=True)
    print(f"$ ABX_AGENT={agent} abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p.stdout
def tid(agent):
    return json.load(open(f"{HOME}/agents/{agent}.json"))["targetId"]
fails = 0
for i, fresh in enumerate("efghij"):
    print(f"### round {i + 1}: a clicks while fresh agent {fresh} opens slow.html")
    abx("a", "open", B + "adv.html?who=a")
    ref = re.search(r'"Big button" \[(e\d+)\]', abx("a", "snapshot")).group(1)
    a_before = tid("a")
    t = threading.Thread(target=abx, args=(fresh, "open", B + f"slow.html?agent={fresh}"))
    t.start(); time.sleep(0.3)
    out = abx("a", "click", ref)
    t.join()
    ok = "new tab" not in out and tid("a") == a_before and tid(fresh) != a_before
    fails += not ok
    print(f"RESULT round {i + 1}: {'PASS' if ok else 'FAIL'} a={tid('a')} {fresh}={tid(fresh)} new-tab-in-a-output={'new tab' in out}\n")
print(f"SUMMARY: {6 - fails}/6 rounds a did not adopt the other agent's window")
