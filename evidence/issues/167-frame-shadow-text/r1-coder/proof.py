"""#167 proof: the #167 commands of a t_abx.py transcript, verbatim (frames.html click results, frames.html?late=1500,
shadow.html). Usage: proof.py <transcript.txt>"""
import re, sys

blocks = re.split(r"(?m)^(?=\$ abx )", open(sys.argv[1], encoding="utf-8").read())
start = next(i for i, b in enumerate(blocks) if b.startswith("$ abx wait --text 'same clicked trusted=true'"))
end = next(i for i, b in enumerate(blocks) if i > start and "frames.html?tag=framecap" in b.split("\n", 1)[0])
shadow = next(i for i, b in enumerate(blocks) if "shadow.html?tag=shadow" in b.split("\n", 1)[0])
print("".join(blocks[start:end] + blocks[shadow:shadow + 4]), end="")
