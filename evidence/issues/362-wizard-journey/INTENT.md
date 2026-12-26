# #362 Multi-step form journey: fill a three-step application and stop before Submit

**Goal.** An agent fills a three-step application with abx and stops on the review page. A new local fixture,
`stealth-check/www/wizard.html`, asks for Full name, Email and Country in step 1. Choosing United States shows a
State dropdown, and 500 ms after the Email field loses focus, `taken@example.test` gets the inline error "This email
is already registered". Step 2 has a "How did you hear about us?" radio group whose Other shows a text box, a
`role=switch` "Email me updates" and a required "I agree" box. Step 3 lists every value above a Submit button that
sends the form with GET to `stealth-check/www/wizard-done.html`, so the server's request log records any submit.
`stealth-check/t_abx.py` drives the journey with abx in a new section.

**Out of scope.** abx code. Real websites.

**Done when / proof.**
- Red first: the new t_abx.py checks, committed alone, fail with no fixture in the tree. Saved as
  `r1-coder/red.txt`.
- In 2 of 2 fresh loads, a scripted abx sequence fills the given values and reaches the review step, which lists
  exactly those values, and the server's request log holds no request for `wizard-done.html`.
- A click on Submit after those runs sends one GET for `wizard-done.html`, so the request-log check can see a submit.
- After `type` of `taken@example.test` into Email and `press Tab`, the snapshot shows the inline error next to the
  field.
- The snapshot lists the State dropdown only after United States is chosen, and the Other text box only after
  Other is.
- The full t_abx.py run passes, with its probe-wide checks covering the wizard pages. Unit suite green.

**Tier.** small: one fixture, one t_abx.py section, no abx code, no new CDP method. The coder writes the failing
checks first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the focus checks of the
integration run will be not-exercised.
