"""Summarize vrepro output: per case and run, every exit code and the state lines (list=, guests=, scrollY=, focused)."""
import re, sys
case = None
for ln in open(sys.argv[1]):
    ln = ln.rstrip()
    m = re.match(r"== (\S+) .*?run (\d+)", ln) or re.match(r"== (F) ", ln)
    if m:
        if case: print(case[0], " ".join(case[1]))
        case = (f"{m.group(1)}#{m.group(2) if m.lastindex > 1 else 1}", [])
    elif case and (ln.startswith("exit=") or re.match(r"(list|guests|scrollY)=", ln) or ln.startswith("focused per")):
        case[1].append(ln.replace("focused per snapshot: ", "focused:").replace(" ", "_") if ln.startswith("focused") else ln)
if case: print(case[0], " ".join(case[1]))
