from abx import human, cli
cases = {
 "R1 stray ZWJ foo+ZWJ+bar": "foo‍bar",
 "R1 stray ZWJ a+ZWJ+e+U+0301": "a‍é",
 "R1 ZWJ family (must stay joined)": "\U0001F468‍\U0001F469‍\U0001F467",
 "R1 eye in bubble": "\U0001F441️‍\U0001F5E8️",
 "R1 heart on fire": "❤️‍\U0001F525",
 "R1 trans flag": "\U0001F3F3️‍⚧️",
 "R1 trailing ZWJ": "ab‍",
 "R2 England flag": "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F",
 "R2 Scotland flag": "\U0001F3F4\U000E0067\U000E0062\U000E0073\U000E0063\U000E0074\U000E007F",
 "R2 lone tag (must be refused)": "\U000E0067",
 "R2 leading ZWJ (must be refused)": "‍abc",
}
esc = lambda s: s.encode('unicode_escape').decode()
for name, t in cases.items():
    print("==", name, esc(t))
    try:
        ks = human.keystrokes(t)
        keys = [human.key_for_char(s) for s in ks]
        print("  keystrokes:", [esc(s) for s in ks])
        print("  keys:", [esc(k["key"]) for k in keys], " codes:", [k["code"] for k in keys])
        print("  join==text:", "".join(ks) == t, " text fields==keystrokes:", [k["text"] for k in keys] == ks)
    except ValueError as e:
        print("  ValueError:", e)
    try:
        cli.parser().parse_args(["type", "e3", t]); print("  cli: accepted")
    except SystemExit as e:
        print("  cli: SystemExit", e.code)
