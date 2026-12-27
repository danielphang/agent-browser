"""rf1 coder: abx's CLI with the click on a field's spin-up arrow. `click_point` on the unit box (the point type's
click takes inside the field) returns (0.9, 0.3): the right tenth, upper third, where Chrome draws a number field's
up arrow. Every other call is abx's own. Usage: uv run --project abx python spin_abx.py <abx args>"""
from abx import cli, human

own = human.click_point
human.click_point = lambda box, rng: (0.9, 0.3) if box == (0, 0, 1, 1) else own(box, rng)
cli.main()
