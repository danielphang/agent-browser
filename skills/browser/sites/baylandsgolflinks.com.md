# baylandsgolflinks.com

- Home page shows a "2027 Links Card" modal on load (close with button "Close modal") and a cookie bar ("Close and accept").
- Book link: top bar "BOOK TEE TIMES" (href /request-tt/) opens a NEW TAB at https://baylandsbw.ezlinksgolf.com/search
  (see sites/baylandsbw.ezlinksgolf.com.md).
- Rotating carousel causes `settle: timeout` on every act here; harmless.
- 2026-12-03: the modal's "Close modal" button is near the end of the outline; default `snapshot` cap (12000) can cut it
  off — use `snapshot --find "close modal"`. Clicking BOOK TEE TIMES with the modal open fails `covered by div`
  (before #2; abx may now name the dialog and its close ref in that error — not yet re-checked on this site).
