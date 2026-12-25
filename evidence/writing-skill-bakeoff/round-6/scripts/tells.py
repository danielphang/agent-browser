"""Count mechanical AI-writing tells per passage. Usage: python3 tells.py FILE.md [FILE.md ...]
Each file has sections headed '## P1' .. '## Pn'. Code (fenced or `inline`) is ignored.
Round-5 copy of eval/scripts/tells.py with two miscounts fixed:
- `unlock\\w*` counted the literal "unlocked screen". The adjective "unlocked" is no longer counted, and "unlock",
  "unlocks" and "unlocking" are skipped when "screen" is within 40 characters on either side.
- An em dash or en dash that is the whole content of a table cell (an empty cell) is no longer counted."""
import re, sys, json, statistics
PHRASES = r"""delve|crucial|pivotal|robust|seamless(?:ly)?|leverag\w*|utiliz\w*|streamlin\w*|comprehensive|landscape|tapestry|
underscor\w*|testament|showcas\w*|foster\w*|enhanc\w*|intricate|realm|vibrant|notably|furthermore|moreover|additionally|
essentially|ultimately|it'?s worth noting|it is (?:important|worth) (?:to note|noting)|in today'?s|plays? an? (?:crucial|key|vital|pivotal) role|
serves as|stands as|boasts?|ensur\w*|empower\w*|game[- ]chang\w*|unlock(?:s|ing)?\b|elevat\w*|harness\w*|holistic|synerg\w*|
in summary|in conclusion|overall,|here'?s (?:the|what|why|how)|let'?s|at its core|when it comes to|a (?:wide|broad) (?:range|array)""".replace('\n','')
HEDGES = r"\b(?:arguably|perhaps|potentially|generally|typically|somewhat|fairly|quite|relatively)\b"
INTENS = r"\b(?:truly|incredibly|extremely|very|really|highly|deeply|simply|just)\b"
NOTX = r"\bnot (?:just|only|merely)\b|\bnot [^.;:]{1,40}?, but\b|\bisn'?t [^.;:]{1,40}?, it'?s\b"
def strip_code(s):
    s = re.sub(r"```.*?```", " ", s, flags=re.S)
    return re.sub(r"`[^`]*`", "CODE", s)
def sections(text):
    parts = re.split(r"^## (P\d+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i+1] for i in range(1, len(parts), 2)}
def body(s):
    return "\n".join(l for l in s.splitlines() if not re.match(r"^(Context|Source):", l))
def stock(low):
    return [m.group(0) for m in re.finditer(PHRASES, low)
            if not (m.group(0).startswith("unlock") and "screen" in low[max(0, m.start() - 40):m.end() + 40])]
def count(s):
    p = strip_code(body(s))
    p = re.sub(r"\|[ \t]*[—–][ \t]*(?=\|)", "| ", p)  # a dash alone in a table cell marks an empty cell
    words = re.findall(r"[A-Za-z][A-Za-z'’-]*", p)
    sents = [x for x in re.split(r"(?<=[.!?])\s+|\n\s*[-*\d.]+\s+|\n\n", p) if re.search(r"[A-Za-z]", x)]
    low = p.lower()
    return {
        "words": len(words),
        "avg_sentence_words": round(len(words) / max(1, len(sents)), 1),
        "em_dash": p.count("—") + len(re.findall(r" – ", p)),
        "stock_phrases": len(stock(low)),
        "hedges": len(re.findall(HEDGES, low)),
        "intensifiers": len(re.findall(INTENS, low)),
        "not_x_but_y": len(re.findall(NOTX, low)),
        "colons_in_prose": len(re.findall(r"[A-Za-z)]: [a-z]", p)),
        "emoji": len(re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", p)),
        "bold_label_items": len(re.findall(r"^\s*(?:[-*]|\d+\.)\s+\*\*[^*]{1,40}:?\*\*:?", body(s), flags=re.M)),
        "trailing_participle": len(re.findall(r",\s+(?:highlighting|underscoring|emphasizing|reflecting|symbolizing|showcasing|ensuring|fostering|contributing to|enhancing|making it)\b", low)),
        "chatbot_residue": len(re.findall(r"i hope this helps|let me know|great question|here is (?:a|an|the)\b", low)),
        "sentence_len_sd": round(statistics.pstdev([len(x.split()) for x in sents]), 1) if len(sents) > 1 else 0,
    }
if __name__ == "__main__":
    out = {}
    for f in sys.argv[1:]:
        secs = sections(open(f).read())
        out[f.split("/")[-1]] = {k: count(v) for k, v in secs.items()}
    print(json.dumps(out, indent=1))
