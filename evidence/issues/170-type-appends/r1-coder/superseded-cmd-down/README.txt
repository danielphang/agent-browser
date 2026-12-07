First design, never pushed: Cmd+ArrowDown in every non-empty field (the issue's proposed fix), at a local commit
eee2131 that was replaced before the first push. Kept because it was measured:
- integration.txt (its --out folder dropped to save space): t_abx.py at eee2131, 128 PASS, 0 FAIL, 5 not exercised (screen locked); its #170 checks then had no
  City combobox and a Count of 5.
- repro-*.jsonl / repro-compare.txt / stepcheck.txt: the same repro and step check on that design (no City/long Count).
Replaced because Cmd+ArrowDown steps a number input and lets an ARIA combobox pick a suggestion (../stepcheck.txt rows
number, cbin, cbta); see DECISIONS.md, #170 entry, "Deviation from the issue's proposed fix".
../float32-count/: a repro run where Count held 123456789; the snapshot read 1234567890 back as 1234567936 (float32
rounding of the spinbutton's AX value), so Count now holds 1234567.
