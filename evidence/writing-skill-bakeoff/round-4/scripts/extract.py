"""Write each arm's reply to <round>/arms/<arm>.md and list the model ids and cost per run. Usage: extract.py ROUND_DIR"""
import json, sys, os, re
R = sys.argv[1]; out = {}
for f in sorted(os.listdir(f"{R}/skills/runs")):
    if not f.endswith(".json"): continue
    j = json.load(open(f"{R}/skills/runs/{f}")); arm = f[:-5]; t = j["result"].strip()
    t = re.sub(r"^```(?:markdown|md)?\n(.*)\n```$", r"\1", t, flags=re.S)  # unwrap a reply fenced as a whole
    open(f"{R}/arms/{arm}.md", "w").write(t + "\n")
    out[arm] = {"models": list(j.get("modelUsage", {}).keys()), "is_error": j.get("is_error"), "cost_usd": j.get("total_cost_usd"),
                "output_tokens": j.get("usage", {}).get("output_tokens"), "input_tokens": j.get("usage", {}).get("input_tokens"),
                "cache_read": j.get("usage", {}).get("cache_read_input_tokens"), "cache_create": j.get("usage", {}).get("cache_creation_input_tokens"),
                "sections": len(re.findall(r"^## P\d+\s*$", t, flags=re.M))}
json.dump(out, open(f"{R}/skills/runs/summary.json", "w"), indent=1); print(json.dumps(out, indent=1))
