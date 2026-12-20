# #358 Popup calendar journey: pick a check-in and check-out date in a two-month picker

**Goal.** An agent sets check-in 2027-02-15 and check-out 2027-02-18 on a hotel-style calendar that opens as a
popup from a read-only field, shows two months and marks past days disabled. A new local fixture,
`stealth-check/www/calendar.html`, fixes "today" at 2026-12-18 and shows December 2026 and January 2027 when it
opens. Each day is a button named by its full date ("Choose Monday, February 15th, 2027") while the cell shows
"15". The second day picked closes the popup and writes the hidden `checkin` and `checkout` inputs, which `#result`
shows. The page logs each click's target and each month change. With `?typed`, the page shows two text fields that
take `MM/DD/YYYY` and write the same hidden inputs. `stealth-check/t_abx.py` drives both variants with abx, and
`skills/browser/SKILL.md` gets a short recipe for popup calendars.

**Out of scope.** abx code. Typing into month and datetime-local inputs (#311), a date field that shows no part
(#312), the date recipe nits (#313) and empty gridcells in the snapshot (#251). Real websites.

**Done when / proof.**
- Red first: the new t_abx.py checks, committed alone, fail with no fixture in the tree. Saved as
  `r1-coder/red.txt`.
- In 3 of 3 fresh loads: click the field, snapshot, click Next once, snapshot, then click the two days by the refs
  of that second snapshot. `#result` shows `checkin=2027-02-15 checkout=2027-02-18`, and the field reads back the
  range.
- In those runs the page's click log holds the field, Next and the two days and nothing else: no disabled day,
  and the only month change came from Next.
- `abx snapshot --find "February 15"` lists the day by its full-date name.
- On the typed variant, `abx type` of `02/15/2027` and `02/18/2027` reaches the same values, 3 of 3 fresh loads.
- The full t_abx.py run passes with its probe-wide checks covering the calendar pages. Unit suite green.
- `skills/browser/SKILL.md` has a popup-calendar recipe: open it, find the day by its full-date name, use Next and
  Previous, read the field back.
- Each abx defect found on the way is proposed as its own issue.

**Tier.** small: one fixture, one t_abx.py section, one SKILL.md bullet; no abx code, no new CDP method. The coder
writes the failing checks first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the focus
checks of the integration run will be not-exercised.
