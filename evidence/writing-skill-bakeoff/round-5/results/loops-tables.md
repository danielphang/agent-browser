**Repair loops: review rounds per document** (8 documents per row: 4 tasks, 2 runs)

| cell | arm | "none" at review 1 | at review 2 | at review 3 | hit the cap | mean review rounds | repairs made | problems listed per review round (1, 2, 3) |
|---|---|---|---|---|---|---|---|---|
| fable-default | A10 | 2 | 2 | 1 | 3 | 2.25 | 13 | 49, 18, 22 |
| fable-default | A11 | 1 | 1 | 2 | 4 | 2.62 | 17 | 73, 43, 18 |
| opus-default | A10 | 0 | 0 | 1 | 7 | 3.00 | 23 | 95, 68, 52 |

**Repair loops: mechanical counts after each round**, sum over the 8 documents (class 1 / class 2 / class 3, then words)

| cell | arm | A0 draft | after repair 1 | after repair 2 | after repair 3 (final) |
|---|---|---|---|---|---|
| fable-default | A10 | 36 / 14 / 0, 1756 words | 36 / 8 / 0, 1970 words | 36 / 8 / 0, 1969 words | 35 / 8 / 0, 2059 words |
| fable-default | A11 | 36 / 14 / 0, 1756 words | 28 / 10 / 0, 2054 words | 10 / 11 / 0, 2235 words | 7 / 12 / 0, 2230 words |
| opus-default | A10 | 34 / 17 / 0, 1557 words | 42 / 3 / 0, 2197 words | 35 / 2 / 0, 2042 words | 25 / 1 / 0, 2152 words |

**Tokens per finished document, all calls counted** (mean over 8 documents; a single-call arm writes 4 documents per call, so each document takes a quarter of it; every clean call carries the CLI's own system prompt in its input)

| cell | arm | calls for 8 documents | input tokens per document | output tokens per document | total per document |
|---|---|---|---|---|---|
| fable-default | A0 | 2 | 2,181 | 1,212 | 3,393 |
| fable-default | A3 | 2 | 2,216 | 1,776 | 3,992 |
| fable-default | A4 | 2 | 2,435 | 1,623 | 4,058 |
| fable-default | A5 | 2 | 3,480 | 1,624 | 5,104 |
| fable-default | A6 | 4 | 5,107 | 2,439 | 7,546 |
| fable-default | A7 | 4 | 5,302 | 2,384 | 7,686 |
| fable-default | A8 | 4 | 5,136 | 3,150 | 8,286 |
| fable-default | A9 | 2 | 2,523 | 1,575 | 4,098 |
| fable-default | A10 | 33 | 31,536 | 11,084 | 42,620 |
| fable-default | A11 | 40 | 38,362 | 13,922 | 52,284 |
| opus-default | A0 | 2 | 1,842 | 1,009 | 2,851 |
| opus-default | A3 | 2 | 1,876 | 1,214 | 3,090 |
| opus-default | A4 | 2 | 2,096 | 1,459 | 3,555 |
| opus-default | A9 | 2 | 2,136 | 1,394 | 3,530 |
| opus-default | A10 | 49 | 37,702 | 12,300 | 50,002 |

The 116 loop calls cost $14.51.
