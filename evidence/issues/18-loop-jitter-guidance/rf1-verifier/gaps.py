import re,sys
for p in sys.argv[1:]:
    line=[l for l in open(p) if re.match(r'^\W*\(?1[\).]',l.strip()) or l.lstrip('*').startswith('(1)')][0]
    ts=re.findall(r'\b(\d\d):(\d\d)\b',line); m=[int(h)*60+int(mi) for h,mi in ts]
    t=[];off=0
    for i,x in enumerate(m):
        if i and x+off<t[-1]: off+=1440
        t.append(x+off)
    gaps=[b-a for a,b in zip(t,t[1:])]
    night=sum(1 for x in m if x>=23*60 or x<7*60)
    day=[g for a,g in zip(t,gaps) if 7*60<=a%1440<23*60 and 7*60<=(a+g)%1440<23*60 and g<8*60]
    print(f"{p.split('/')[-1]} checks={len(m)} checks_23-07={night} max_daytime_gap={max(day)}min min_gap={min(gaps)}min on_:00/:30={sum(1 for x in m if x%30==0)}")
