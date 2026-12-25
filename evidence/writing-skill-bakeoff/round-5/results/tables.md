**Class 1, house rules: `check.py` hits, sum over 8 drafts (run 1 + run 2)**

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | 36 (19+17); bare IDs 34, "not X" forms 2, clefts 0 | 31 (17+14); bare IDs 29, "not X" forms 2, clefts 0 | 31 (13+18); bare IDs 29, "not X" forms 2, clefts 0 | 34 (18+16); bare IDs 32, "not X" forms 2, clefts 0 |
| A1 generic nudge (13 words) | 36 (18+18); bare IDs 34, "not X" forms 2, clefts 0 | 36 (18+18); bare IDs 34, "not X" forms 2, clefts 0 | 35 (17+18); bare IDs 33, "not X" forms 2, clefts 0 | 30 (15+15); bare IDs 28, "not X" forms 2, clefts 0 |
| A2 named sources (22 words) | 36 (18+18); bare IDs 34, "not X" forms 2, clefts 0 | not run | not run | not run |
| A3 habits named (72 words) | **7 (5+2); bare IDs 7, "not X" forms 0, clefts 0** | 15 (5+10); bare IDs 15, "not X" forms 0, clefts 0 | 5 (5+0); bare IDs 5, "not X" forms 0, clefts 0 | **11 (5+6); bare IDs 11, "not X" forms 0, clefts 0** |
| A4 `RULES.md` (455 words) | 8 (2+6); bare IDs 8, "not X" forms 0, clefts 0 | 4 (3+1); bare IDs 4, "not X" forms 0, clefts 0 | 2 (1+1); bare IDs 2, "not X" forms 0, clefts 0 | 9 (2+7); bare IDs 9, "not X" forms 0, clefts 0 |
| A5 `SKILL.md` (2,398 words) | 7 (1+6); bare IDs 7, "not X" forms 0, clefts 0 | not run | not run | not run |
| A6 A0 draft + self-review | 33 (20+13); bare IDs 31, "not X" forms 2, clefts 0 | not run | not run | not run |
| A7 A0 draft + checker loop | **0 (0+0); bare IDs 0, "not X" forms 0, clefts 0** | not run | not run | not run |
| A8 A3 draft + self-review | 22 (12+10); bare IDs 20, "not X" forms 2, clefts 0 | not run | not run | not run |
| A9 rules the model wrote | 30 (15+15); bare IDs 29, "not X" forms 1, clefts 0 | not run | not run | 36 (20+16); bare IDs 34, "not X" forms 2, clefts 0 |
| A10 A0 draft + repair loop, generated rules | 35 (18+17); bare IDs 33, "not X" forms 2, clefts 0 | not run | not run | 25 (11+14); bare IDs 22, "not X" forms 3, clefts 0 |
| A11 A0 draft + repair loop, generated rules + house rules | **7 (4+3); bare IDs 5, "not X" forms 2, clefts 0** | not run | not run | not run |
| match line: max(A4, A5) + 2 | 10 | 6 | 4 | 11 |

**Class 2, habits Claude knows and still produces: bold-label items plus scaffolding lead-ins, sum over 8 drafts (run 1 + run 2)**

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | 14 (8+6); bold labels 13, lead-ins 1 | 14 (8+6); bold labels 13, lead-ins 1 | 9 (4+5); bold labels 8, lead-ins 1 | 17 (1+16); bold labels 17, lead-ins 0 |
| A1 generic nudge (13 words) | **6 (3+3); bold labels 5, lead-ins 1** | 8 (5+3); bold labels 5, lead-ins 3 | **7 (1+6); bold labels 7, lead-ins 0** | **8 (4+4); bold labels 4, lead-ins 4** |
| A2 named sources (22 words) | **7 (4+3); bold labels 5, lead-ins 2** | not run | not run | not run |
| A3 habits named (72 words) | **5 (3+2); bold labels 3, lead-ins 2** | **2 (1+1); bold labels 1, lead-ins 1** | **1 (0+1); bold labels 0, lead-ins 1** | **2 (0+2); bold labels 0, lead-ins 2** |
| A4 `RULES.md` (455 words) | 2 (1+1); bold labels 0, lead-ins 2 | 5 (1+4); bold labels 3, lead-ins 2 | 6 (1+5); bold labels 5, lead-ins 1 | 10 (5+5); bold labels 8, lead-ins 2 |
| A5 `SKILL.md` (2,398 words) | 6 (3+3); bold labels 6, lead-ins 0 | not run | not run | not run |
| A6 A0 draft + self-review | **6 (6+0); bold labels 5, lead-ins 1** | not run | not run | not run |
| A7 A0 draft + checker loop | 14 (8+6); bold labels 13, lead-ins 1 | not run | not run | not run |
| A8 A3 draft + self-review | 10 (4+6); bold labels 6, lead-ins 4 | not run | not run | not run |
| A9 rules the model wrote | **6 (1+5); bold labels 4, lead-ins 2** | not run | not run | **4 (3+1); bold labels 0, lead-ins 4** |
| A10 A0 draft + repair loop, generated rules | **8 (6+2); bold labels 7, lead-ins 1** | not run | not run | **1 (1+0); bold labels 0, lead-ins 1** |
| A11 A0 draft + repair loop, generated rules + house rules | 12 (8+4); bold labels 7, lead-ins 5 | not run | not run | not run |
| match line: max(A4, A5) + 2 | 8 | 7 | 8 | 12 |

**Class 3, habits Claude avoids by default: em dashes, stock phrases, hedges, chatbot residue, trailing participles, sum over 8 drafts (run 1 + run 2)**

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | **0 (0+0)** | **0 (0+0)** | **0 (0+0)** | **0 (0+0)** |
| A1 generic nudge (13 words) | **0 (0+0)** | **0 (0+0)** | **0 (0+0)** | **0 (0+0)** |
| A2 named sources (22 words) | **0 (0+0)** | not run | not run | not run |
| A3 habits named (72 words) | **0 (0+0)** | 6 (6+0) | **0 (0+0)** | **0 (0+0)** |
| A4 `RULES.md` (455 words) | 0 (0+0) | 0 (0+0) | 0 (0+0) | 0 (0+0) |
| A5 `SKILL.md` (2,398 words) | 0 (0+0) | not run | not run | not run |
| A6 A0 draft + self-review | **0 (0+0)** | not run | not run | not run |
| A7 A0 draft + checker loop | **0 (0+0)** | not run | not run | not run |
| A8 A3 draft + self-review | **0 (0+0)** | not run | not run | not run |
| A9 rules the model wrote | **0 (0+0)** | not run | not run | **0 (0+0)** |
| A10 A0 draft + repair loop, generated rules | **0 (0+0)** | not run | not run | **0 (0+0)** |
| A11 A0 draft + repair loop, generated rules + house rules | **0 (0+0)** | not run | not run | not run |
| match line: max(A4, A5) + 2 | 2 | 2 | 2 | 2 |

**Class 2 cross-check: bold-led list items of any length plus lead-ins** (`tells.py` counts a bold lead-in only up to 40 characters)

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | 16 (9+7) | 15 (8+7) | 10 (4+6) | 20 (3+17) |
| A1 generic nudge (13 words) | 8 (4+4) | 10 (6+4) | 10 (3+7) | 12 (6+6) |
| A2 named sources (22 words) | 8 (4+4) | not run | not run | not run |
| A3 habits named (72 words) | 5 (3+2) | 3 (1+2) | 1 (0+1) | 2 (0+2) |
| A4 `RULES.md` (455 words) | 10 (5+5) | 10 (5+5) | 6 (1+5) | 10 (5+5) |
| A5 `SKILL.md` (2,398 words) | 7 (3+4) | not run | not run | not run |
| A6 A0 draft + self-review | 6 (6+0) | not run | not run | not run |
| A7 A0 draft + checker loop | 16 (9+7) | not run | not run | not run |
| A8 A3 draft + self-review | 14 (6+8) | not run | not run | not run |
| A9 rules the model wrote | 10 (3+7) | not run | not run | 4 (3+1) |
| A10 A0 draft + repair loop, generated rules | 8 (6+2) | not run | not run | 1 (1+0) |
| A11 A0 draft + repair loop, generated rules + house rules | 12 (8+4) | not run | not run | not run |
| match line | 12 | 12 | 8 | 12 |

**Judges, run 1 of each cell: gate fails of 8 judgments (4 tasks, 2 judges), mean D3 and mean D7.** The two anchors have 8 judgments per packet.

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | 8/32 fails; D3 3.81; D7 3.34 | 1/8 fails; D3 4.00; D7 3.75 | 2/8 fails; D3 4.00; D7 4.25 | 5/8 fails; D3 3.75; D7 3.75 |
| A1 generic nudge (13 words) | 2/8 fails; D3 4.00; D7 3.75 | 0/8 fails; D3 4.00; D7 4.25 | 0/8 fails; D3 4.25; D7 3.88 | 4/8 fails; D3 3.88; D7 3.62 |
| A2 named sources (22 words) | 3/8 fails; D3 4.25; D7 4.00 | not run | not run | not run |
| A3 habits named (72 words) | 4/8 fails; D3 4.25; D7 4.00 | 2/8 fails; D3 4.00; D7 4.62 | 1/8 fails; D3 4.25; D7 4.75 | 4/8 fails; D3 3.88; D7 4.50 |
| A4 `RULES.md` (455 words) | 2/8 fails; D3 4.75; D7 4.38 | 2/8 fails; D3 4.25; D7 3.88 | 0/8 fails; D3 4.25; D7 4.38 | 1/8 fails; D3 4.25; D7 3.88 |
| A5 `SKILL.md` (2,398 words) | 5/32 fails; D3 4.34; D7 4.12 | not run | not run | not run |
| A6 A0 draft + self-review | 0/8 fails; D3 3.75; D7 4.12 | not run | not run | not run |
| A7 A0 draft + checker loop | 3/8 fails; D3 4.62; D7 3.38 | not run | not run | not run |
| A8 A3 draft + self-review | 0/8 fails; D3 3.88; D7 4.38 | not run | not run | not run |
| A9 rules the model wrote | 1/8 fails; D3 3.75; D7 4.12 | not run | not run | 3/8 fails; D3 3.50; D7 4.50 |
| A10 A0 draft + repair loop, generated rules | 1/8 fails; D3 3.88; D7 3.75 | not run | not run | 4/8 fails; D3 3.75; D7 4.25 |
| A11 A0 draft + repair loop, generated rules + house rules | 1/8 fails; D3 4.25; D7 4.12 | not run | not run | not run |

**Judges, by judge model (Fable-default column)**

| arm | Opus judge: fails, D3, D7 | Fable judge: fails, D3, D7 |
|---|---|---|
| A0 brief only | 3/16; 3.69; 3.25 | 5/16; 3.94; 3.44 |
| A1 generic nudge (13 words) | 1/4; 3.75; 3.50 | 1/4; 4.25; 4.00 |
| A2 named sources (22 words) | 1/4; 4.25; 4.00 | 2/4; 4.25; 4.00 |
| A3 habits named (72 words) | 2/4; 4.00; 4.00 | 2/4; 4.50; 4.00 |
| A4 `RULES.md` (455 words) | 1/4; 4.50; 4.50 | 1/4; 5.00; 4.25 |
| A5 `SKILL.md` (2,398 words) | 2/16; 4.25; 4.06 | 3/16; 4.44; 4.19 |
| A6 A0 draft + self-review | 0/4; 3.50; 4.00 | 0/4; 4.00; 4.25 |
| A7 A0 draft + checker loop | 1/4; 4.50; 3.25 | 2/4; 4.75; 3.50 |
| A8 A3 draft + self-review | 0/4; 3.75; 4.25 | 0/4; 4.00; 4.50 |
| A9 rules the model wrote | 1/4; 3.50; 3.75 | 0/4; 4.00; 4.50 |
| A10 A0 draft + repair loop, generated rules | 1/4; 3.50; 3.50 | 0/4; 4.25; 4.00 |
| A11 A0 draft + repair loop, generated rules + house rules | 1/4; 4.00; 3.75 | 0/4; 4.50; 4.50 |

**Anchors by packet (both judges)**

| anchor | by packet |
|---|---|
| A0 brief only | packet-1: 3/8 fails; D3 4.00; D7 3.38 | packet-2: 1/8 fails; D3 3.88; D7 3.25 | packet-3: 3/8 fails; D3 3.62; D7 3.38 | packet-4: 1/8 fails; D3 3.75; D7 3.38 |
| A5 `SKILL.md` (2,398 words) | packet-1: 2/8 fails; D3 4.38; D7 4.25 | packet-2: 1/8 fails; D3 4.38; D7 4.12 | packet-3: 1/8 fails; D3 4.38; D7 4.00 | packet-4: 1/8 fails; D3 4.25; D7 4.12 |

**Effort on Fable: low against high, sum over 8 drafts (run 1 + run 2), and mean tokens per run**

| arm | class | low | high | gap | largest run-to-run gap | effect? | output tokens low | output tokens high | thinking tokens low | thinking tokens high |
|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 1 | 31 (17+14) | 31 (13+18) | 0 | 5 | no | 5170 | 11033 | 2293 | 8065 |
| A0 | 2 | 14 (8+6) | 9 (4+5) | 5 | 2 | yes | 5170 | 11033 | 2293 | 8065 |
| A0 | 3 | 0 (0+0) | 0 (0+0) | 0 | 0 | no | 5170 | 11033 | 2293 | 8065 |
| A1 | 1 | 36 (18+18) | 35 (17+18) | 1 | 1 | no | 4854 | 12118 | 2014 | 9075 |
| A1 | 2 | 8 (5+3) | 7 (1+6) | 1 | 5 | no | 4854 | 12118 | 2014 | 9075 |
| A1 | 3 | 0 (0+0) | 0 (0+0) | 0 | 0 | no | 4854 | 12118 | 2014 | 9075 |
| A3 | 1 | 15 (5+10) | 5 (5+0) | 10 | 5 | yes | 5120 | 12227 | 2355 | 9412 |
| A3 | 2 | 2 (1+1) | 1 (0+1) | 1 | 1 | no | 5120 | 12227 | 2355 | 9412 |
| A3 | 3 | 6 (6+0) | 0 (0+0) | 6 | 6 | no | 5120 | 12227 | 2355 | 9412 |
| A4 | 1 | 4 (3+1) | 2 (1+1) | 2 | 2 | no | 6168 | 14218 | 2858 | 10910 |
| A4 | 2 | 5 (1+4) | 6 (1+5) | 1 | 4 | no | 6168 | 14218 | 2858 | 10910 |
| A4 | 3 | 0 (0+0) | 0 (0+0) | 0 | 0 | no | 6168 | 14218 | 2858 | 10910 |

**Usage per run: output tokens (thinking tokens), seconds**

| arm | Fable default r1 | r2 | Fable low r1 | r2 | Fable high r1 | r2 | Opus default r1 | r2 |
|---|---|---|---|---|---|---|---|---|
| A0 | 4856 (1931), 45 s | 4843 (1969), 43 s | 5104 (2174), 46 s | 5237 (2412), 48 s | 10326 (7472), 93 s | 11740 (8658), 109 s | 4187 (1512), 36 s | 3885 (1274), 31 s |
| A1 | 5628 (2637), 52 s | 5854 (2902), 55 s | 4311 (1508), 38 s | 5398 (2520), 49 s | 11937 (8859), 110 s | 12298 (9291), 115 s | 5834 (2842), 48 s | 4887 (2083), 39 s |
| A2 | 6574 (3639), 61 s | 5986 (3124), 56 s | not run | not run | not run | not run | not run | not run |
| A3 | 6219 (3296), 57 s | 7985 (5154), 73 s | 4552 (1900), 40 s | 5687 (2810), 51 s | 12486 (9624), 116 s | 11968 (9200), 110 s | 4896 (2284), 42 s | 4816 (2156), 39 s |
| A4 | 6238 (2902), 55 s | 6743 (3374), 60 s | 6555 (3213), 58 s | 5781 (2502), 51 s | 15307 (11938), 138 s | 13129 (9883), 116 s | 5617 (2434), 45 s | 6054 (2860), 50 s |
| A5 | 6393 (3434), 58 s | 6600 (3493), 58 s | not run | not run | not run | not run | not run | not run |
| A6 | 4990 (2123), 44 s | 4824 (2023), 41 s | not run | not run | not run | not run | not run | not run |
| A7 | 4878 (1832), 40 s | 4496 (1566), 38 s | not run | not run | not run | not run | not run | not run |
| A8 | 6208 (3288), 55 s | 4784 (1906), 41 s | not run | not run | not run | not run | not run | not run |
| A9 | 6494 (3511), 58 s | 6107 (3057), 59 s | not run | not run | not run | not run | 5858 (2871), 47 s | 5290 (2692), 43 s |
| A10 | not run | not run | not run | not run | not run | not run | not run | not run |
| A11 | not run | not run | not run | not run | not run | not run | not run | not run |

Total cost of the 46 calls: $13.67. A6, A7 and A8 rows give the second call only. A10 and A11 are in loops-tables.md.
