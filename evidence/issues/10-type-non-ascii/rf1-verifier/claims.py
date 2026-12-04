# Re-check every concrete claim in SKILL.md's abx type entry against the CLI parser.
from abx import cli
cases = [
  ("accept", "José Ñoño 東京"), ("accept", "😀"), ("accept", "❤️"), ("accept", "👍🏽"),
  ("accept", "a　b"), ("accept", "a b"),
  ("refuse", "a\tb"), ("refuse", "a\nb"), ("refuse", "a\x07b"),
  ("refuse", "👨‍👩‍👧"), ("refuse", "🏳️‍🌈"),
  ("refuse", "‎שלום"), ("refuse", "‏مرحبا"), ("refuse", "co­op"),
]
bad = 0
for want, s in cases:
    try:
        cli.parser().parse_args(["type", "e3", s]); got = "accept"
    except SystemExit as e:
        got = f"refuse(exit {e.code})" if e.code == 2 else f"exit {e.code}"
    ok = got.startswith(want)
    bad += not ok
    print("OK " if ok else "BAD", want, "->", got, ascii(s))
print("mismatches:", bad)
raise SystemExit(1 if bad else 0)
