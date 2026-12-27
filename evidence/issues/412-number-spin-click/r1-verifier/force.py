"""Run the abx CLI with human.click_point forced to fractions FORCE=fx,fy of the box abx aims at (verifier tool)."""
import os, sys
from abx import human, cli
f = os.environ.get("FORCE")
if f:
    fx, fy = map(float, f.split(","))
    human.click_point = lambda box, rng: (box[0] + box[2] * fx, box[1] + box[3] * fy)
sys.exit(cli.main(sys.argv[1:]))
