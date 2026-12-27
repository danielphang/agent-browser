# Output lines, JS dialogs and errors

## Every line abx can print

Line 1 of stdout is `ok` or `error: <reason>`; details follow. Usage errors (exit 2) are the exception: they print
only a usage message on stderr, before Chrome is touched. Half an emoji that the page itself cut off prints as
`\ud83d` (or another `\udXXX`): that is the page's text, not an abx error.

Every act command ends with `url=<url> title=<title>`. Extra lines, when relevant:

- `new tab: <url>`: a link opened a new tab, and abx switched to it; later commands act there. The line can also
  come at the start of any command when a page opened a tab late, for example while an earlier `wait` or `snapshot`
  ran. After a click that opened a new tab, the act does not wait for that tab's page; `new tab:` names the URL it
  is loading, or `?` when Chrome does not show that URL, as for a tab a page script opened.
- `closed tab: <url>`: the tab you were in closed itself, as a seat, date or sign-in picker does once you pick, or the
  user closed it. You are back in the tab that opened it, and the act's `url=` line is that tab. The line can also
  come at the start of any command when the tab closed after the last one.
- `settle: timeout`: the page kept changing for 10 s (20 s for `open`), which is normal for pages with tickers, clocks
  or ads. Take a snapshot anyway and check.
- `settle: cycling text (…)`: abx stopped waiting because the page only repeated text it had already shown: a
  carousel, a loading animation, or a pause in loading on a page with a carousel. After a click whose script
  navigates late, the `url=` line can still show the page you clicked from. If the page or content you expected is
  not there, `abx wait --text "<expected>"` or snapshot again.
- `screenshot: <path>`: saved on errors. Look at it.
- `dialog: <alert|confirm|prompt|beforeunload> "<text>" -> dismissed|accepted`. On a dismissed confirm or prompt it is
  followed by ` (to answer OK instead, rerun with --dialog accept)`. See JS dialogs below.
- `site notes: <path>`: this repo has notes for the host you just landed on. Read that file before going on. abx says
  it once per host until it opens a new window.
- `download: <file> (completed)`, before the url line: the click or `open` made Chrome save a file (a statement, an
  invoice, a ticket), and the tab stays on its page. Tell the user it is in the agent Chrome's download folder,
  `~/Downloads` unless they changed it, under that name or with ` (1)` added if the folder already has one. Don't
  repeat the act: each repeat saves another copy. `(canceled)`: nothing was saved. `(inProgress)`: not finished after
  15 s; tell the user to check the download in the agent window. A link that downloads through a new tab saves the
  file with no `download:` line and the same `url=`: don't click it again; ask the user to check their downloads.
- `url=? (page still loading; run snapshot)` replaces the url line when the page was still loading after the action.
  A site that takes over 15 s to answer makes the act take that long too. The action itself happened: don't repeat
  it, take a snapshot.
- `HTTP 404` (or another 4xx or 5xx) after the url line: the page answered with that status; the act itself
  succeeded. A page Chrome shows again from its cache (often after `back`) sent nothing to the site, and an error
  status there prints as `HTTP 429 (from Chrome's cache; nothing was sent)`. For 429 and 503, see
  `references/pacing.md`.
- `load failed: ERR_…` after the url line: a click, press or back led to a page that could not be reached at all
  (refused, DNS, bad port). The url line shows the URL it tried, and the page is Chrome's error page.

## JS dialogs

When an act opens an alert, confirm or prompt, abx closes it after a short pause and prints
`dialog: confirm "Delete this item?" -> dismissed`. By default it answers Cancel: an alert just closes, and a prompt
returns nothing. To answer OK instead, repeat the same act with `--dialog accept` (any act command takes it; a prompt
gets its pre-filled text). Read the dialog text first: OK on "Delete …?", "Confirm purchase?" and the like is a
commit, so ask the user (Rules, Autonomy).

A "Leave site?" dialog (the page holds unsaved changes, often what you typed) that `back`, `open`, a click or a key
raises is answered Cancel too, so you stay on the page, and the act exits 3:
`error: this page asks before leaving ("Leave site?") and abx stayed on it — ask the user whether to leave …`.
Leaving drops those changes: ask the user, and only if they say leave, repeat the act with `--dialog accept`. When
`back` would close the tab, the dialog stays up in the window for the user to answer instead, and `back` exits 3
with the tab open: hand it to the user and don't retry. If the tab closes after all, your next command continues in
the tab that opened it and starts with `closed tab: <url>`.

A dialog that a page in a new tab shows while it loads (a link that opens a tab which alerts at once) is not closed:
you get `page not responding` (exit 3). So does a page that asks again every time it is answered (about 30 s of
`dialog:` lines, then exit 3 with the last dialog still open). abx closes only dialogs its own act opened in the
current tab, and every command times out until the dialog is closed: ask the user to close it in the agent window,
then `abx snapshot`.

## Errors you will see

- `error: stale ref, run snapshot`: a new page loaded since your snapshot. Take a new one.
- `error: no previous page in this tab`: the agent's own window, or a tab whose opener is gone. `back` never closes
  these.
- `error: navigation failed: net::ERR_…`.
- `error: this tab closed and no tab that opened it is open; …`: your next command starts in a new, blank agent
  window.
- `error: the tab closed before <command> finished: …` with `closed tab: <url>`: the tab closed while abx was still
  typing, moving the pointer or clicking. You are in the tab that opened it. Part of the action may not have
  happened: snapshot and check before going on.
- `error: this tab closed; …`: it closed while abx was reading it (during `wait` or `snapshot`), or after an act sent
  its action. The action may have happened, so snapshot to check before you repeat it. Your next command starts with
  `closed tab: <url>` in the tab that opened it.
- `error: the tab crashed ("Aw, Snap!") — run abx open <url> to load the page again`: a heavy page can crash the tab.
  `abx open` the URL from your last `url=` line, then snapshot; `abx back` works there too and goes to the page
  before it. In a crashed tab each command takes about 15 s.
- `error: the page is still loading (the site has not answered yet) — run abx snapshot in a moment`: a slow site, an
  `open` it got no answer from in 30 s, or a command while a page is still on its way. The page still comes. Don't
  repeat an act; snapshot, or `abx wait --text "<expected>"`, in a moment. If it still says so after a minute or two,
  the site is not answering: `abx open` the URL from your last `url=` line to leave it, and tell the user.
- `snapshot` and `text` say `error: the page is still loading, or the link that opened this tab led to no page — …`
  when the tab has no page to read: its page is on its way, as above, or the link that opened the tab got no page (a
  link answered with 204 No Content). Snapshot again in a moment; if it still says so in a tab a link opened,
  `abx back` closes that tab.
