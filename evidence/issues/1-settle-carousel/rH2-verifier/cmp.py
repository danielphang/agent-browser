import json,sys
rows=[json.loads(l) for l in open(sys.argv[1])]
b=[r for r in rows if r["impl"]=="branch"]; m=[r for r in rows if r["impl"]=="base"]
print(f"{'row':5} {'page':28} {'cmd':5} {'branch s':>8} {'main s':>7} {'b-m':>6}  {'branch settle':14} {'main settle':12} mk_b  mk_m  note")
for x,y in zip(b,m):
    assert x["url"]==y["url"] and x["cmd"]==y["cmd"]
    def s(r): return "timeout" if any("timeout" in l for l in r["settle"]) else ("cycling" if any("cycling" in l for l in r["settle"]) else "-")
    d=x["secs"]-y["secs"]; note=[]
    if d>1.0: note.append("BRANCH SLOWER >1s")
    if y["marker_in_text"] and x["marker_in_text"] is False: note.append("content lost on branch" + (" (flagged cycling)" if s(x)=="cycling" else " UNFLAGGED"))
    if x["exit"]!=y["exit"]: note.append(f"exit {x['exit']} vs {y['exit']}")
    print(f"{x['row']:5} {x['url'].rsplit('/',1)[1]:28} {x['cmd']:5} {x['secs']:8.2f} {y['secs']:7.2f} {d:6.2f}  {s(x):14} {s(y):12} {str(x['marker_in_text']):5} {str(y['marker_in_text']):5} {'; '.join(note)}")
