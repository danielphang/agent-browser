"""Run abx in this process with an audit hook that records every file it opens whose name ends in profiles.json.

    <venv python> noread.py <abx argv...>     (environment as for abx)
"""
import sys

opened = []
sys.addaudithook(lambda event, args: event == "open" and str(args[0]).endswith("profiles.json")
                 and opened.append(str(args[0])))
from abx import cli  # noqa: E402

try:
    cli.main(sys.argv[1:])
except SystemExit as e:
    print(f"exit={e.code}")
finally:
    print(f"profiles.json opened: {opened or 'never'}")
