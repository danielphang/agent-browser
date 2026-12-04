# baylandsbw.ezlinksgolf.com (Baylands Golf Links booking, EZLinks)

- /search: date textbox "Select a date to reserve a tee time (MM/DD/YYYY)". `type <ref> "MM/DD/YYYY" --clear`, then
  `press Enter`, worked. After that, `wait --text "12/04/2026 /"` (the date you typed): the summary box reads
  "12/04/2026 / 2 players".
- Results are lazy-loaded: the first `text` showed ~20 tee-time cards; `scroll down 20000` then `text` again for more.
  The "N tee times" header count was higher than the number of cards (116 vs 29 seen on 2026-12-04).
- No login needed to see times. Defaults: 2 players, 5 AM–7 PM, all pricing options checked.
- 2026-12-03 (searching 12/07/2026): header said "80 tee times", page showed 20 cards (12:00–3:50 PM); scrolling and
  re-reading added none, the screenshot showed the full grid with nothing below it. The header count isn't the number of open slots.
