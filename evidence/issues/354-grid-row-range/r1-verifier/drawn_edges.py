"""r1 verifier (#354): what page._drawn prints for inputs the unit tests do not try. Run: cd abx && uv run python <this>"""
from abx.page import _drawn
for count, idx in [("500", ["1", "2", "600"]), ("0", ["1", "2"]), ("3", []), ("0", []), (" 500 ", ["1"]),
                   ("٥٠٠", ["١", "2"]), ("500", ["-3", "1"]), ("500", ["01", "1"]), ("1e3", ["1"]), ("-1", ["0"])]:
    print(repr(count), idx, "->", repr(_drawn(count, idx)))
