# Checks every input SKILL.md now names, against the real argument parser.
from abx import cli
cases = {"accept": ["José Ñoño 東京", "👍", "❤️", "山田　太郎", "10 000"],
         "refuse": ["a\tb", "a\nb", "👨‍👩‍👧", "🏳️‍🌈", "‎שלום", "‏שלום", "co­op"]}
bad = 0
for want, items in cases.items():
    for s in items:
        try: cli.parser().parse_args(["type", "e3", s]); got = "accept"
        except SystemExit as e: got = f"refuse(exit {e.code})"
        ok = got.startswith(want); bad += not ok
        print("OK " if ok else "BAD", want, repr(s), "->", got)
raise SystemExit(bad)
