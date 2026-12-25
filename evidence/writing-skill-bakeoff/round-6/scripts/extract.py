"""Write each run's reply to ROUND_DIR/drafts/CELL/ARM-RUN.md and the usage of every run to ROUND_DIR/results/usage.json.
Usage: extract.py ROUND_DIR"""
import json, sys, os, re
R = sys.argv[1]; out = {}
for cell in sorted(os.listdir(f"{R}/runs")):
    if not os.path.isdir(f"{R}/runs/{cell}") or cell == "clean-check": continue   # clean-check holds the test question, not drafts
    os.makedirs(f"{R}/drafts/{cell}", exist_ok=True)
    for f in sorted(os.listdir(f"{R}/runs/{cell}")):
        if not f.endswith(".json"): continue
        j = json.load(open(f"{R}/runs/{cell}/{f}")); name = f[:-5]; t = j["result"].strip()
        t = re.sub(r"^```(?:markdown|md)?\n(.*)\n```$", r"\1", t, flags=re.S)  # unwrap a reply fenced as a whole
        open(f"{R}/drafts/{cell}/{name}.md", "w").write(t + "\n"); u = j.get("usage", {})
        out[f"{cell}/{name}"] = {"models": list(j.get("modelUsage", {}).keys()), "is_error": j.get("is_error"), "cost_usd": j.get("total_cost_usd"),
            "duration_ms": j.get("duration_ms"), "output_tokens": u.get("output_tokens"),
            "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
            "input_tokens": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0),
            "raw_input_tokens": u.get("input_tokens"), "cache_read": u.get("cache_read_input_tokens"), "cache_creation": u.get("cache_creation_input_tokens"),
            "sections": re.findall(r"^## (P\d+)\s*$", t, flags=re.M), "words": len(t.split())}
os.makedirs(f"{R}/results", exist_ok=True); json.dump(out, open(f"{R}/results/usage.json", "w"), indent=1)
bad = {k: v for k, v in out.items() if v["is_error"] or v["sections"] != ["P1", "P2", "P3", "P4"]}
print(len(out), "runs;", "bad:", bad)
