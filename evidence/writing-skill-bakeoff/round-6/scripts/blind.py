"""Build the two blinded judge packets of round 6. Usage: blind.py ROUND6_DIR ROUND5_DIR JUDGE_DIR KEY_DIR SEED
Packet 1 holds run 1 of the five Fable versions (A0, A3, A4, B1, B3). Packet 2 holds run 1 of the five Opus versions.
Each packet also holds two anchors: round 5's Fable-default A0 run-1 and A5 run-1 drafts, the same two texts every
round-5 packet held. So each task has 7 candidates, labelled A-G. The judges get every line of each task as the
writers got it (Context, Source and material), as in round 5. Each task in each packet gets its own shuffle, seeded
by SEED, the packet number and the task id. The key goes to KEY_DIR only: keep that folder out of the judges' reach."""
import re, json, random, sys, os
R6, R5, J, K, SEED = sys.argv[1:6]; os.makedirs(J, exist_ok=True); os.makedirs(K, exist_ok=True)
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1].strip() for i in range(1, len(p), 2)}
tasks = secs(open(f"{R6}/tasks.md").read()); ARMS = ["A0", "A3", "A4", "B1", "B3"]
vers = {f"round-6/{cell}/{a}": secs(open(f"{R6}/drafts/{cell}/{a}-r1.md").read()) for cell in ("fable-default", "opus-default") for a in ARMS}
anchors = ["round-5/fable-default/A0", "round-5/fable-default/A5"]
for a in anchors: vers[a] = secs(open(f"{R5}/drafts/fable-default/{a.split('/')[-1]}-r1.md").read())
assert all(set(v) == set(tasks) for v in vers.values())
packets = [anchors + [f"round-6/fable-default/{a}" for a in ARMS], anchors + [f"round-6/opus-default/{a}" for a in ARMS]]
labels = "ABCDEFG"; key = {}
for pi, names in enumerate(packets, 1):
    out = ["# Judge packet %d\n\nFor each task: the TASK exactly as the writers got it (a Context line that says what to write and for whom, a Source line, "
           "then the material), then candidate drafts labelled A–%s in random order. Every candidate was written from that material alone.\n" % (pi, labels[len(names) - 1])]
    key[f"packet-{pi}"] = {}
    for pid in sorted(tasks, key=lambda x: int(x[1:])):
        order = names[:]; random.Random(f"{SEED}-{pi}-{pid}").shuffle(order)
        key[f"packet-{pi}"][pid] = dict(zip(labels, order))
        out.append(f"\n---\n\n# {pid}\n\n## {pid} TASK\n\n{tasks[pid]}\n")
        for lab, name in zip(labels, order): out.append(f"\n## {pid} candidate {lab}\n\n{vers[name][pid]}\n")
    open(f"{J}/packet-{pi}.md", "w").write("\n".join(out))
    print(f"packet-{pi}: {len(names)} versions, {len(' '.join(out).split())} words", names)
json.dump(key, open(f"{K}/key.json", "w"), indent=1)
