# 00 spike — raw CDP refs across reconnect
Stage: spike · round — · role: orchestrator · 2026-12-03 · verdict: PASS
Script: `spike_ax.py` (run with the scratchpad `stealthtest` uv env against Chrome 158 on port 9333, probe page on :8765).
Stdout (verbatim):
```
AX nodes 60 in 0.006 s
button 'Click me' 5
textbox 'type here' 1
quad after reconnect [48, 441, 179, 441, 179, 482, 48, 482]
isolated eval {'vis': 'visible', 'hit': True, 'txt': 'Click me'}
target 65D584FE55F78A8C5BDFF69CDBCD35DF
```
Probe summary of the last log line: webdriver False, cdpNow False, cdpEver False, untrustedInput False, inputs 8,
inputHidden 0, inputUnfocused 0, events `mmmcmmmckk`. Raw lines: `probe-log-tail.jsonl`.
Caveat: `focus: True` may be because Chrome was frontmost; not a focus-emulation test.
