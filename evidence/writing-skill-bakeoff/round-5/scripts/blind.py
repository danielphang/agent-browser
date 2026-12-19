"""Build blinded judge packets for round 5. Usage: blind.py ROUND_DIR JUDGE_DIR KEY_DIR SEED [OUT_DIR]
Packets 1 to 3 hold the first nine arms (A0 to A8). Packet 4 holds the arms added later (A9, A10, A11), with the same
two anchors. With OUT_DIR, every packet and the key are written there, to compare with packets already judged.
Round 4's packet stripped each task's `Source:` line, so the judges never saw a file path the writers saw. Here the
judges get every line of each task as the writers got it (Context, Source and material).
Versions: run 1 of every cell and arm. Each packet holds at most 10 versions of a task, and every packet holds the
Fable-default A0 and A5 drafts as anchors. Each task in each packet gets its own shuffle, seeded by SEED, the packet
number and the task id. Keys go to KEY_DIR only: keep that folder out of the judges' reach."""
import re, json, random, sys, os
R, J, K, SEED = sys.argv[1:5]
if len(sys.argv) > 5: J = K = sys.argv[5]
os.makedirs(J, exist_ok=True); os.makedirs(K, exist_ok=True); LATER = ("A9", "A10", "A11")
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1].strip() for i in range(1, len(p), 2)}
tasks = secs(open(f"{R}/tasks.md").read())
vers = {}
for cell in sorted(os.listdir(f"{R}/drafts")):
    for f in sorted(os.listdir(f"{R}/drafts/{cell}")):
        if f.endswith("-r1.md"):
            s = secs(open(f"{R}/drafts/{cell}/{f}").read()); assert set(s) == set(tasks), (cell, f); vers[f"{cell}/{f[:-6]}"] = s
anchors = ["fable-default/A0", "fable-default/A5"]; rest = sorted(v for v in vers if v not in anchors and v.split("/")[1] not in LATER)
random.Random(f"{SEED}-split").shuffle(rest)
n = -(-len(rest) // 8); packets = [anchors + rest[i::n] for i in range(n)]   # at most 8 others per packet, sizes even
later = sorted(v for v in vers if v.split("/")[1] in LATER)
if later: packets.append(anchors + later)
labels = "ABCDEFGHIJ"; key = {}
for pi, names in enumerate(packets, 1):
    assert len(names) <= 10
    out = ["# Judge packet %d\n\nFor each task: the TASK exactly as the writers got it (a Context line that says what to write and for whom, a Source line, "
           "then the material), then candidate drafts labelled A–%s in random order. Every candidate was written from that material alone.\n" % (pi, labels[len(names) - 1])]
    key[f"packet-{pi}"] = {}
    for pid in sorted(tasks, key=lambda x: int(x[1:])):
        order = names[:]; random.Random(f"{SEED}-{pi}-{pid}").shuffle(order)
        key[f"packet-{pi}"][pid] = dict(zip(labels, order))
        out.append(f"\n---\n\n# {pid}\n\n## {pid} TASK\n\n{tasks[pid]}\n")
        for lab, name in zip(labels, order): out.append(f"\n## {pid} candidate {lab}\n\n{vers[name][pid]}\n")
    open(f"{J}/packet-{pi}.md", "w").write("\n".join(out))
    print(f"packet-{pi}: {len(names)} versions, {len(' '.join(out).split())} words", sorted(names))
json.dump(key, open(f"{K}/key.json", "w"), indent=1)
