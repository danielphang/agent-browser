# Why `back` does not check the opener's visibility (r1 coder, design change after the tests commit)

The tests commit (`007b520`) required `back` to fail when the opener stays `document.visibilityState = hidden` after
the close (meant to catch Chrome showing another tab than the opener, TELLS B5). Two integration runs on the locked
screen failed that way on the real path (`integration-try1-visibility-timeout.txt`, 1.6 s poll; then a 5 s poll,
`integration-try2-visibility-5s.txt`) although the opener was
the right tab. The spike (`spike-visibility.py` → `spike-visibility.txt`, throwaway Chrome on 9335, local page,
screen locked per `spike-screen-state.txt`) shows why the signal is unsound:

- while a session with `Emulation.setFocusEmulationEnabled` is attached to the opener, it reports `visible` even when
  the new tab is also `visible` and in front (line `7.63 opened … opener vis ['visible', …] new vis ['visible', …]`);
- after the close it stays `visible` while that connection lives, and reports `hidden` as soon as a new connection
  reads it (`15.78 new conn opener ['hidden', …]`): on a locked screen (or a covered window, TELLS A10) the window is
  occluded, so every tab without focus emulation is hidden.

So visibility says "is focus emulation on / is the window occluded", not "is this the tab Chrome shows". abx has no
allowlisted way to ask which tab is active, and must not bring one forward (`Target.activateTarget`,
`Page.bringToFront` are forbidden). The check is removed; the residual (Chrome shows a sibling the opener opened
earlier, abx acts in the opener under focus emulation) is the existing B6 class and is recorded in TELLS.md B11.
