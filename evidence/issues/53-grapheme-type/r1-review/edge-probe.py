from abx import human, cli
cases = {
 "eye_in_bubble": "\U0001F441️‍\U0001F5E8️",
 "england_flag": "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F",
 "e_three_marks": "é̂̃",
 "hangul_jamo": "각",
}
for name, t in cases.items():
    try:
        ks = human.keystrokes(t)
        print(name, "keystrokes:", [s.encode('unicode_escape').decode() for s in ks])
        print("  keys:", [human.key_for_char(s)["key"].encode('unicode_escape').decode() for s in ks])
    except ValueError as e:
        print(name, "ValueError:", e)
    try:
        cli.parser().parse_args(["type", "e3", t]); print("  cli: accepted")
    except SystemExit as e:
        print("  cli: SystemExit", e.code)
