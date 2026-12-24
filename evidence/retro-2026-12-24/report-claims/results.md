# Replay of `report.py --check` on past stale-report findings

Written by `replay.py`. It ran `dev-skills/devel-workflow/scripts/report.py --check` from the working tree.

Each row of the second table is one finding from `findings.json`, in file order. The check ran on the issue's
evidence folder at the parent of the pull-request commit that added the finding's round folder.

"about" comes from `labels.tsv`: `rounds` (REPORT.md predates a round), `count` (REPORT.md states a stale test
count), `missing` (no REPORT.md), `other` (REPORT.md text that needs a reader) and `pr-only` (the PR body or
another file). A finding is caught when the check prints a line of the kind the finding is about. A finding
about both `rounds` and `count` is in both of those rows.

| about | findings | caught | missed | flagged, unrelated | silent | not reconstructed |
|---|---|---|---|---|---|---|
| rounds | 73 | 68 | 5 | 0 | 0 | 0 |
| count | 12 | 9 | 3 | 0 | 0 | 0 |
| missing | 8 | 8 | 0 | 0 | 0 | 0 |
| rounds, count or missing | 83 | 76 | 7 | 0 | 0 | 0 |
| other or pr-only | 74 | 0 | 0 | 54 | 18 | 2 |
| all | 157 | 76 | 7 | 54 | 18 | 2 |

| n | issue | round folder | finding | about | pull request | commit | outcome | check output and note |
|---|---|---|---|---|---|---|---|---|
| 1 | 1-settle-carousel | r1-review | RV-1 | rounds | 35 | aa4653ad | caught: rounds | REPORT.md never names round folder r1-coder/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r3-coder/; REPORT.md never names round folder r4-design-review/; REPORT.md never names round folder r4-designer/; REPORT.md never names round folder rH-coder/; REPORT.md never names round folder rH-verifier/; REPORT.md never names round folder rH2-verifier/; REPORT.md never names round folder rf1-coder/; REPORT.md states 125 passed but never 278, the highest unit count in the folder (rH-coder/pytest.txt); REPORT.md states 42 PASS but never 70, the highest integration count in the folder (rH2-verifier/integration.txt) |
| 2 | 11-close-js-dialogs | r3-review | RV3-1 | rounds,count | 54 | 596dac20 | caught: count, rounds | REPORT.md never names round folder c2-coder/; REPORT.md never names round folder c2-verifier/; REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r2-review/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder r3-coder/; REPORT.md never names round folder r4-verifier/; REPORT.md never names round folder r5-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/; REPORT.md states 150 passed but never 406, the highest unit count in the folder (c2-coder/unit.txt) |
| 3 | 110-delete-dead-spikes | r1-review | R1 | pr-only | 121 | ca0961b2 | flagged, unrelated | no REPORT.md |
| 4 | 110-delete-dead-spikes | r1-verifier | V2 | pr-only | 121 | e7fb1ec5 | flagged, unrelated | no REPORT.md |
| 5 | 110-delete-dead-spikes | r2-review | RV2-3 | missing | 121 | ad6d6e57 | caught: missing | no REPORT.md |
| 6 | 110-delete-dead-spikes | r2-verifier | V2 | pr-only | 121 | d70ec1df | flagged, unrelated | no REPORT.md |
| 7 | 110-delete-dead-spikes | rvf1-verifier | R1 | pr-only | 121 | 6397cf32 | flagged, unrelated | no REPORT.md |
| 8 | 114-pacer-turns | r1-review | RV1 | rounds | 190 | d31f6f9a | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 9 | 14-nav-header-parity | r1-review | R1 | pr-only | 59 | 1d22fb83 | flagged, unrelated | no REPORT.md |
| 10 | 14-nav-header-parity | r2-review | R1 | pr-only | 59 | 7219087e | flagged, unrelated | no REPORT.md |
| 11 | 14-nav-header-parity | r3-review | R1 | pr-only | 59 | a334d98d | flagged, unrelated | no REPORT.md |
| 12 | 14-nav-header-parity | r4-verifier | V4L3-1 | count | 59 | 73f5ecf0 | missed | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r2-review/; REPORT.md never names round folder rf1-coder/; REPORT.md never names round folder rf1-verifier/; REPORT.md never names round folder rf2-coder/; the report states the latest count (474) in another row; the stale row says 160 passed is the latest run |
| 13 | 14-nav-header-parity | review3 | RV3-1 | other | 59 | 8c8a1287 | flagged, unrelated | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r2-review/; REPORT.md never names round folder r4-verifier/; REPORT.md never names round folder review2/; REPORT.md never names round folder rf1-coder/; REPORT.md never names round folder rf1-verifier/; REPORT.md never names round folder rf2-coder/; REPORT.md never names round folder rf4-coder/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/ |
| 14 | 14-nav-header-parity | rf1-verifier | R1 | pr-only | 59 | 363fa1ee | flagged, unrelated | no REPORT.md |
| 15 | 14-nav-header-parity | rf2-verifier | R1 | pr-only | 59 | c872bb86 | flagged, unrelated | no REPORT.md |
| 16 | 140-caps-check-gap | r1-review | R1-1 | rounds | 392 | aeeeaf9b | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 17 | 146-closed-tab-opener | r1-review | R146-1 | pr-only | 232 | b2ad044c | flagged, unrelated | no REPORT.md |
| 18 | 146-closed-tab-opener | r3-review | R3-3 | rounds,count | 232 | cc66beac | caught: count, rounds | REPORT.md never names round folder c2-coder/; REPORT.md never names round folder r4-verifier/; REPORT.md states 604, 602 passed but never 903, the highest unit count in the folder (c2-coder/unit.txt); REPORT.md states 128, 129, 132, 2 PASS but never 230, the highest integration count in the folder (c2-coder/integration.txt) |
| 19 | 146-closed-tab-opener | rvf1-verifier | VF1-1 | pr-only | 232 | 23b87fee | flagged, unrelated | no REPORT.md |
| 20 | 15-tells-status | r1-verifier | V1 | pr-only | 69 | a38ef5ac | flagged, unrelated | no REPORT.md |
| 21 | 15-tells-status | r2-review | R2-1 | missing | 69 | 0991e3d4 | caught: missing | no REPORT.md |
| 22 | 163-surrogate-output | r2-review | R5 | rounds | 192 | c9adb15e | caught: rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/ |
| 23 | 164-type-refuses-non-text | r1-review | RV1 | pr-only | 194 | c9a275e3 | flagged, unrelated | REPORT.md never names round folder r2-verifier/ |
| 24 | 164-type-refuses-non-text | r1-verifier | V2 | other | 194 | b8b85577 | silent |  |
| 25 | 166-challenge-once-per-document | r1-review | RV1-3 | rounds | 213 | f56745b0 | caught: rounds | REPORT.md never names round folder r3-verifier/ |
| 26 | 168-newtab-focus-checks | r2-review | R168-3 | rounds | 221 | 36ccd304 | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 27 | 17-pacing-check | r1-review2 | R2-1 | rounds | 44 | a9178688 | caught: rounds | REPORT.md never names round folder r4-verifier/; REPORT.md states 115, 916 passed but never 919, the highest unit count in the folder (r4-verifier/trial-merge-main-tests.txt) |
| 28 | 17-pacing-check | r2-review | R3-1 | pr-only | 44 | 24d6d2ed | flagged, unrelated | REPORT.md never names round folder rvf1-verifier/ |
| 29 | 17-pacing-check | rvf1-verifier | V5-1 | other | 44 | 09e6a898 | silent |  |
| 30 | 172-port-profile-boundary | r2-review | RV2-3 | rounds | 237 | 8debdfc4 | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 31 | 173-lsof-timeout | r1-review | R1 | other | 240 | 919335c7 | flagged, unrelated | REPORT.md never names round folder r1-verifier/; REPORT.md states 129 PASS but never 130, the highest integration count in the folder (r1-coder/flakes.txt) |
| 32 | 173-lsof-timeout | r1-verifier | V1 | other | 240 | 605531e9 | flagged, unrelated | REPORT.md states 129 PASS but never 130, the highest integration count in the folder (r1-coder/flakes.txt) |
| 33 | 173-lsof-timeout | r1-verifier | V2 | other | 240 | 605531e9 | flagged, unrelated | REPORT.md states 129 PASS but never 130, the highest integration count in the folder (r1-coder/flakes.txt) |
| 34 | 174-sticky-bar-click | r1-review | RV3 | pr-only | 243 | c63cf640 | flagged, unrelated | no REPORT.md |
| 35 | 175-landed-domain-reset | r1-review | RV1 | rounds | 193 | c072d486 | caught: rounds | REPORT.md never names round folder r3-verifier/ |
| 36 | 175-landed-domain-reset | r2-review | RW3 | other | 193 | 794ac01b | flagged, unrelated | REPORT.md never names round folder rvf1-verifier/ |
| 37 | 175-landed-domain-reset | r3-review | RV5-1 | rounds | 193 | 37a89a24 | caught: rounds | REPORT.md never names round folder r4-verifier/ |
| 38 | 176-open-needs-scheme | r1-review | RV3 | other | 245 | eafde924 | flagged, unrelated | REPORT.md never names round folder r2-verifier/ |
| 39 | 178-snapshot-control-states | r1-review | R3 | rounds | 249 | 6c7d378b | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 40 | 181-clipped-click-point | r3-review | R3-N2 | rounds | 258 | dc801a45 | caught: rounds | REPORT.md never names round folder r4-verifier/ |
| 41 | 183-mouse-path-viewport | r1-verifier | V2 | pr-only | 264 | 804b491d | flagged, unrelated | no REPORT.md |
| 42 | 184-skill-portable-path | r1-review | RV2 | rounds | 196 | 6d2009a7 | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 43 | 184-skill-portable-path | r2-review | R2-1 | rounds | 196 | 9f15743e | caught: rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/ |
| 44 | 185-log-redaction-hang-tests | r1-review | R2 | rounds | 198 | a33f4375 | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 45 | 186-docs-drift | r1-review | R1 | rounds | 200 | 13c23412 | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 46 | 187-frame-probe | r1-verifier | V2 | other | 266 | fb22ef69 | silent |  |
| 47 | 188-upload-in-t-abx | r1-review | RV3 | rounds | 268 | 0eab909f | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 48 | 189-paced-wait-limit | r1-review | RV1 | rounds | 204 | 52c1e85c | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 49 | 189-paced-wait-limit | r2-review | RR3 | rounds | 204 | 57874219 | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 50 | 197-act-list-test | r1-verifier | V4 | missing | 367 | 2aae58b3 | caught: missing | no REPORT.md |
| 51 | 2-name-covering-dialog | r1-review | RV1 | rounds | 41 | 99fc427f | caught: rounds | REPORT.md never names round folder l3-design-review/; REPORT.md never names round folder l3-designer/; REPORT.md never names round folder r1-coder/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder r3-coder/; REPORT.md never names round folder rH-coder/; REPORT.md never names round folder rH-verifier/; REPORT.md never names round folder rf1-coder/; REPORT.md never names round folder rf1-verifier/; REPORT.md states 143 passed but never 473, the highest unit count in the folder (rf1-coder/unit.txt) |
| 52 | 201-lone-orphan-tab | r1-review | R1 | rounds | 366 | 31ff9fca | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 53 | 209-key-window-prev-keyup | r1-review | RV1-N3 | rounds | 390 | d15d4b56 | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 54 | 228-chip-type-drop | r1-review | R1-228-1 | pr-only | 419 | 3e1c13ee | flagged, unrelated | REPORT.md never names round folder r2-verifier/ |
| 55 | 228-chip-type-drop | r2-review | R2-228-2 | rounds | 419 | ef86c47b | caught: rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder rvf1-verifier/ |
| 56 | 23-cite-chrome136-source | r1-verifier | V1 | pr-only | 30 | 46d2f40a | flagged, unrelated | no REPORT.md |
| 57 | 233-prerender-frame-id | r1-review | R233-2 | pr-only | 337 | 5c49690b | flagged, unrelated | no REPORT.md |
| 58 | 235-slow-page-not-hung | r1-review2 | RV2-235-1 | rounds,count | 333 | 7a8bdf61 | caught: count, rounds | REPORT.md never names round folder r4-verifier/; REPORT.md states 226, 219 PASS but never 227, the highest integration count in the folder (r4-verifier/integration.txt) |
| 59 | 235-slow-page-not-hung | r2-review | R2-235-3 | rounds | 333 | 3cd7f6f9 | caught: rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder rvf1-verifier/; REPORT.md states 772 passed but never 774, the highest unit count in the folder (rvf1-coder/pytest.txt) |
| 60 | 270-unreported-checks | r1-review | R4 | rounds | 376 | da482352 | caught: rounds | REPORT.md never names round folder r2-verifier/; REPORT.md states 844, 34, 845, 14 passed but never 862, the highest unit count in the folder (r2-verifier/merged-unit.txt); REPORT.md states 220, 139 PASS but never 227, the highest integration count in the folder (r2-verifier/integration-merged.txt) |
| 61 | 271-chrome-main-pid | r1-review | R1-STALE-REPORT | rounds | 381 | e11fa1bb | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 62 | 273-wait-text-whitespace | r1-verifier | V2 | other | 291 | b01f96ad | silent |  |
| 63 | 273-wait-text-whitespace | r2-verifier | R2-1 | pr-only | 291 | 4a2c9dbf | silent |  |
| 64 | 273-wait-text-whitespace | r3-review | RV3-1 | rounds | 291 | 9d7be764 | caught: rounds | REPORT.md never names round folder r4-verifier/ |
| 65 | 274-required-invalid-states | r1-review | RV3 | rounds | 292 | 7696b6d6 | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 66 | 274-required-invalid-states | r1-verifier | V1 | pr-only | 292 | 3f17c22c | silent |  |
| 67 | 276-challenge-status-backoff | r1-review | R1-N2 | pr-only | 297 | c7b28bd6 | silent |  |
| 68 | 276-challenge-status-backoff | r1-verifier | V1-N1 | other | 297 | 6c6a04c4 | silent |  |
| 69 | 277-disabled-click-refuse | r1-review | R2 | rounds | 299 | 201b249c | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 70 | 278-presentational-iframe | r1-review | R1 | rounds | 300 | dcbe0caa | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 71 | 280-block-title-match | r1-review | R1-N1 | rounds | 304 | 8d084bc1 | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 72 | 282-ref-document-binding | r1-verifier | V2 | other | 308 | c1d925c3 | silent |  |
| 73 | 283-date-field-type | r1-review | R5 | rounds | 310 | f57081f1 | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 74 | 283-date-field-type | r2-review | R2-2 | rounds | 310 | e244d33f | caught: rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/ |
| 75 | 285-cached-entry-pacing | r1-review | RV285-1 | pr-only | 317 | 92256bf0 | flagged, unrelated | no REPORT.md |
| 76 | 286-contenteditable-textbox | r1-verifier | V2 | pr-only | 319 | 52c1c0ef | silent |  |
| 77 | 287-wheel-under-pointer | r2-review | R287-R2-4 | rounds | 322 | 3639518a | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 78 | 288-scroll-keep-pointer | r2-review | R2-288-1 | pr-only | 325 | 8e682fe8 | flagged, unrelated | REPORT.md never names round folder rvf1-verifier/ |
| 79 | 289-crashed-tab-open | r1-review | R289-1 | rounds | 328 | 8bf8b31e | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 80 | 289-crashed-tab-open | r1-verifier | V289-1 | rounds | 328 | 29549565 | missed | the round that raised the finding is the round that outdated the report; its folder is not committed yet at this state |
| 81 | 289-crashed-tab-open | r2-review | R2-289-4 | other | 328 | 58f28cf0 | flagged, unrelated | REPORT.md never names round folder rvf1-verifier/ |
| 82 | 29-readme-schedule-local-chrome | r2-review | R2-N3 | missing | 87 | 0490f151 | caught: missing | no REPORT.md |
| 83 | 29-readme-schedule-local-chrome | review2 | RV2-N2 | missing | 87 | 8a5c087a | caught: missing | no REPORT.md |
| 84 | 290-download-report | r1-review | R290-1 | pr-only | 329 | 749e96b1 | flagged, unrelated | REPORT.md never names round folder r1-verifier/ |
| 85 | 290-download-report | r2-review | R2-290-2 | rounds | 329 | e04e6fb6 | caught: rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder rvf1-verifier/ |
| 86 | 290-download-report | rvf1-verifier | RVF1-V1 | pr-only | 329 | 01d4e88b | flagged, unrelated | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/ |
| 87 | 3-snapshot-modal-first | r1-review2 | RV-1 | rounds,count | 37 | dc4d6512 | caught: count, rounds | REPORT.md never names round folder c2-coder/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r4-verifier/; REPORT.md never names round folder r5-verifier/; REPORT.md never names round folder rf1-verifier/; REPORT.md never names round folder rf2-coder/; REPORT.md never names round folder rf4-coder/; REPORT.md states 121 passed but never 293, the highest unit count in the folder (r5-verifier/pytest.txt) |
| 88 | 3-snapshot-modal-first | r2-review | R4 | pr-only | 37 | 90aa81f1 | not reconstructed | the commit has no evidence folder for the issue |
| 89 | 301-frame-owner-roles | r1-review | RV3 | rounds | 430 | e8b77dca | caught: rounds | REPORT.md never names round folder r3-verifier/ |
| 90 | 301-frame-owner-roles | r2-review | R2-2 | rounds | 430 | 8e1cc038 | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 91 | 307-harness-loopback-no-proxy | r1-review | RV2 | rounds | 386 | af8334b4 | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 92 | 307-harness-loopback-no-proxy | r2-review | R2-1 | rounds,count | 386 | e909660d | caught: count, rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/; REPORT.md states 880, 881 passed but never 910, the highest unit count in the folder (rvf1-coder/unit.txt); REPORT.md states 226, 227 PASS but never 230, the highest integration count in the folder (rvf1-verifier/it-branch-noproxy.txt) |
| 93 | 307-harness-loopback-no-proxy | r2-review | R2-2 | pr-only | 386 | e909660d | flagged, unrelated | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/; REPORT.md states 880, 881 passed but never 910, the highest unit count in the folder (rvf1-coder/unit.txt); REPORT.md states 226, 227 PASS but never 230, the highest integration count in the folder (rvf1-verifier/it-branch-noproxy.txt) |
| 94 | 307-harness-loopback-no-proxy | rvf1-verifier | RVF1-V1 | pr-only | 386 | d8ff1dc8 | flagged, unrelated | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md states 880, 881 passed but never 910, the highest unit count in the folder (rvf1-coder/unit.txt); REPORT.md states 226, 227 PASS but never 228, the highest integration count in the folder (rvf1-coder/it-branch-proxied.txt) |
| 95 | 309-ref-check-after-wait | r1-review | R1 | rounds | 422 | aea55c33 | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 96 | 309-ref-check-after-wait | r2-review | R2-1 | other | 422 | eaffdf7c | flagged, unrelated | REPORT.md never names round folder rvf1-verifier/ |
| 97 | 336-newtab-about-blank | r1-review | RV4 | rounds | 414 | 34e8a174 | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 98 | 345-type-settle | r1-review | R345-2 | other | 369 | fb8d2ed6 | flagged, unrelated | REPORT.md never names round folder r1-verifier/; REPORT.md states 218, 1, 771 passed but never 773, the highest unit count in the folder (r1-verifier/merged-main-unit.txt) |
| 99 | 345-type-settle | r1-review | R345-3 | pr-only | 369 | fb8d2ed6 | flagged, unrelated | REPORT.md never names round folder r1-verifier/; REPORT.md states 218, 1, 771 passed but never 773, the highest unit count in the folder (r1-verifier/merged-main-unit.txt) |
| 100 | 345-type-settle | r2-review | R2-345-1 | rounds,count | 369 | 2c0f8e72 | caught: count, rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/; REPORT.md states 218, 1, 771 passed but never 1500, the highest unit count in the folder (rvf1-coder/mutation-rates.txt); the count line names a 1500-case mutation run (rvf1-coder/mutation-rates.txt), a run with more cases than the unit suite |
| 101 | 346-range-thumb-click | r1-review | R346-2 | rounds | 373 | 91f5b48d | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 102 | 346-range-thumb-click | r2-review | R2-346-1 | rounds,count | 373 | eb459472 | caught: count, rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/; REPORT.md states 780, 820 passed but never 841, the highest unit count in the folder (rvf1-coder/unit.txt) |
| 103 | 348-wait-gone-url | r1-review | RV-5 | missing | 435 | fc25963c | caught: missing | no REPORT.md |
| 104 | 348-wait-gone-url | r2-review | R2-N2 | other | 435 | fcc2d98f | flagged, unrelated | no REPORT.md |
| 105 | 349-wait-state | r1-review | R5 | pr-only | 446 | a2dba5b1 | flagged, unrelated | REPORT.md never names round folder r2-verifier/ |
| 106 | 350-tabs-list | r1-review | RV350-3 | rounds | 375 | 4949bca8 | caught: rounds | REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder rf1-coder/ |
| 107 | 350-tabs-list | r1-verifier | V350-1 | other | 375 | c5f32e66 | silent |  |
| 108 | 351-forward | r1-verifier | V351-1 | other | 438 | 93d8b306 | silent |  |
| 109 | 353-table-sort-state | r1-review | R353-2 | pr-only | 440 | 01726c88 | flagged, unrelated | REPORT.md never names round folder r2-verifier/ |
| 110 | 354-grid-row-range | r1-review | R354-1 | pr-only | 444 | 408c8ffe | flagged, unrelated | REPORT.md never names round folder r2-verifier/ |
| 111 | 356-autocomplete-journey | r2-review | R2-356-1 | rounds | 418 | e19ae727 | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 112 | 356-autocomplete-journey | rvf1-verifier | RVF1-N1 | rounds | 418 | d17af104 | missed | the round that raised the finding is the round that outdated the report; its folder is not committed yet at this state |
| 113 | 357-slider-journey | r1-review | R357-4 | other | 423 | 60d97950 | flagged, unrelated | REPORT.md never names round folder r1-verifier/ |
| 114 | 357-slider-journey | r1-verifier | V357-1 | other | 423 | 391080c8 | silent |  |
| 115 | 358-popup-calendar | r2-review | R2-358-1 | rounds | 403 | f2644dc7 | caught: rounds | REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/ |
| 116 | 359-shop-journey | r1-review | RV2 | rounds | 410 | f09b9931 | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 117 | 359-shop-journey | r2-review | RV2-1 | rounds,count | 410 | 2b7fe72b | caught: rounds | REPORT.md never names round folder rvf1-verifier/; the count line stays silent: the number 262 appears elsewhere in the report, in a quoted finding |
| 118 | 359-shop-journey | rvf1-verifier | RVF1-N1 | rounds | 410 | cebdee91 | missed | the round that raised the finding is the round that outdated the report; its folder is not committed yet at this state |
| 119 | 360-press-chords | r1-coder | C360-3 | other | 400 | 43bb79e9 | not reconstructed | the commit has no evidence folder for the issue |
| 120 | 360-press-chords | r2-review | RR2-2 | rounds | 400 | a7379f5a | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 121 | 361-compare-tabs-journey | r2-review | N1 | rounds | 428 | fa36e670 | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 122 | 362-wizard-journey | r1-verifier | V2 | pr-only | 405 | 474a2ad3 | silent |  |
| 123 | 362-wizard-journey | r2-review | R2-6 | rounds | 405 | ef5fe44d | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 124 | 363-settings-saved-message | r1-review | R363-1 | rounds | 399 | 64035b6f | caught: rounds | REPORT.md never names round folder r2-verifier/ |
| 125 | 363-settings-saved-message | r1-verifier | V363-2 | other | 399 | bf98e47c | silent |  |
| 126 | 363-settings-saved-message | r1-verifier | V363-3 | other | 399 | bf98e47c | silent |  |
| 127 | 363-settings-saved-message | r2-verifier | V363-4 | rounds | 399 | 503c3243 | missed | the round that raised the finding is the round that outdated the report; its folder is not committed yet at this state |
| 128 | 364-pdf-viewer-spike | r1-review | R1 | rounds | 394 | 03fe66cb | caught: rounds | REPORT.md never names round folder r1-verifier/ |
| 129 | 364-pdf-viewer-spike | r2-review | R2-1 | other | 394 | 2ddac81b | flagged, unrelated | REPORT.md never names round folder rvf1-verifier/ |
| 130 | 364-pdf-viewer-spike | r2-review | R2-2 | rounds | 394 | 2ddac81b | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 131 | 364-pdf-viewer-spike | rvf1-verifier | V1 | other | 394 | 60b9bd98 | silent |  |
| 132 | 4-prove-focus-restore | r1-review | RV2 | pr-only | 26 | d70f5ba2 | flagged, unrelated | no REPORT.md |
| 133 | 4-prove-focus-restore | r1-review | RV4 | other | 26 | d70f5ba2 | flagged, unrelated | no REPORT.md |
| 134 | 4-prove-focus-restore | r1-verifier | V1 | other | 26 | 76da3a02 | flagged, unrelated | no REPORT.md |
| 135 | 4-prove-focus-restore | r2-review | R2V2 | other | 26 | dad92834 | flagged, unrelated | no REPORT.md |
| 136 | 4-prove-focus-restore | r2-verifier | R2V2 | other | 26 | b699feaf | flagged, unrelated | no REPORT.md |
| 137 | 4-prove-focus-restore | r2-verifier | R2V3 | other | 26 | b699feaf | flagged, unrelated | no REPORT.md |
| 138 | 4-prove-focus-restore | rf1-verifier | RF1V1 | count | 26 | 64ab58ed | missed | no REPORT.md; the finding is about the repo-root REPORT.md of the first build; the issue's evidence folder has no REPORT.md at this state |
| 139 | 42-modal-dialog-inert-click | r1-verifier | V2 | pr-only | 88 | 0a285bab | flagged, unrelated | no REPORT.md |
| 140 | 5-ci-unit-tests | r1-review | R3 | pr-only | 25 | c961f710 | flagged, unrelated | no REPORT.md |
| 141 | 6-native-select | r1-review | R4 | rounds,count | 48 | cd2e55fb | caught: count, rounds | REPORT.md never names round folder c2-coder/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r3-coder/; REPORT.md never names round folder r4-verifier/; REPORT.md never names round folder r5-verifier/; REPORT.md never names round folder rf4-coder/; REPORT.md states 142 passed but never 331, the highest unit count in the folder (r5-verifier/pytest.txt); REPORT.md states 44 PASS but never 74, the highest integration count in the folder (c2-coder/integration.txt) |
| 142 | 6-native-select | r2-review | RV2-3 | rounds | 48 | c16f4f82 | caught: rounds | REPORT.md never names round folder c2-coder/; REPORT.md never names round folder r1-review/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder r2-coder/; REPORT.md never names round folder r3-coder/; REPORT.md never names round folder r4-verifier/; REPORT.md never names round folder r5-verifier/; REPORT.md never names round folder rf4-coder/; REPORT.md never names round folder rvf1-coder/; REPORT.md never names round folder rvf1-verifier/; REPORT.md states 142 passed but never 333, the highest unit count in the folder (rvf1-coder/pytest.txt); REPORT.md states 44 PASS but never 74, the highest integration count in the folder (c2-coder/integration.txt) |
| 143 | 62-outer-zero-hidden | r1-review | R2 | pr-only | 97 | bd15b7d1 | flagged, unrelated | no REPORT.md |
| 144 | 62-outer-zero-hidden | review3 | RR1 | other | 97 | a47033d5 | flagged, unrelated | REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder review2/; REPORT.md never names round folder rvf2-coder/; REPORT.md never names round folder rvf2-verifier/ |
| 145 | 62-outer-zero-hidden | review3 | RR2 | rounds | 97 | a47033d5 | caught: rounds | REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder review2/; REPORT.md never names round folder rvf2-coder/; REPORT.md never names round folder rvf2-verifier/ |
| 146 | 64-portable-it-base | r1-verifier | V64-1 | pr-only | 99 | 581095e6 | silent |  |
| 147 | 64-portable-it-base | review2 | RV4 | rounds | 99 | cb46ab6f | caught: rounds | REPORT.md never names round folder r1-verifier/; REPORT.md states 193 passed but never 346, the highest unit count in the folder (r1-verifier/rebased-tests.txt) |
| 148 | 66-click-statictext | r2-review | R3-S1 | missing | 89 | 3a3b38f5 | caught: missing | no REPORT.md |
| 149 | 66-click-statictext | review2 | R2-N4 | missing | 89 | 512ba63c | caught: missing | no REPORT.md |
| 150 | 73-screenshot-css-px | r1-verifier-loop3 | V3-3 | pr-only | 93 | 16a51c61 | flagged, unrelated | no REPORT.md |
| 151 | 73-screenshot-css-px | r2-review | R2-1 | pr-only | 93 | 7b0a5de8 | flagged, unrelated | no REPORT.md |
| 152 | 73-screenshot-css-px | r2-verifier | V2-1 | pr-only | 93 | 7478feb3 | flagged, unrelated | no REPORT.md |
| 153 | 8-file-upload | r1-review | R1-3 | rounds,count | 65 | 251e85f9 | caught: count, rounds | REPORT.md never names round folder c2-coder/; REPORT.md never names round folder c2-verifier/; REPORT.md never names round folder r1-verifier/; REPORT.md never names round folder r2-verifier/; REPORT.md never names round folder r3-coder/; REPORT.md never names round folder r4-verifier/; REPORT.md states 205 passed but never 491, the highest unit count in the folder (c2-coder/unit.txt); REPORT.md states 21 PASS but never 98, the highest integration count in the folder (c2-coder/integration-t_abx.txt) |
| 154 | 8-file-upload | r2-review | R2-2 | rounds | 65 | b31b1486 | caught: rounds | REPORT.md never names round folder rvf1-verifier/ |
| 155 | 8-file-upload | r3-review | R3-5 | rounds | 65 | 24b26ab8 | caught: rounds | REPORT.md never names round folder rvf2-verifier/ |
| 156 | 8-file-upload | rvf1-verifier | RVF1-V1 | rounds | 65 | 3a8e1bfa | missed | the round that raised the finding is the round that outdated the report; its folder is not committed yet at this state |
| 157 | 81-not-exercised-status | r1-review2 | RV2-1 | rounds | 84 | faf52e66 | caught: rounds | REPORT.md never names round folder r1-verifier/; REPORT.md states 202 passed but never 344, the highest unit count in the folder (r1-verifier/rebased-tests.txt); REPORT.md states 49 PASS but never 74, the highest integration count in the folder (r1-verifier/integration.txt) |
