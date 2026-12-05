"""Design reviewer #1: stream-carousel with a 1.5 s server stall mid-stream (row 4b candidate)."""
import importlib.util, sys
spec = importlib.util.spec_from_file_location("mr", sys.argv[1]); 
src = open(sys.argv[1]).read().split("label = sys.argv[1]")[0]
g = {"__name__": "mr"}; exec(src, g)
def stalled(t):  # words 1..10 by 1.5 s, stall until 3.0 s, then the rest
    n = int(t / 0.15) if t < 1.5 else 10 if t < 3.0 else min(10 + int((t - 3.0) / 0.15), 33)
    return "Answer\n" + g["slide"](t) + "\nAnswer:" + "".join(f" w{k}" for k in range(1, n + 1)) + (" STREAM-COMPLETE" if n >= 33 else "")
ok, t, text = g["run"](stalled, max_s=20)
print(g["KIND"], ok, t, "STREAM-COMPLETE" in text, repr(text[-40:]))
