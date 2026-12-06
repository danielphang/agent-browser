First probes for #171 (main 826c34a, Chrome 158.0.8127.108), kept as the record of how the final repro was chosen.
They ran an earlier repro.py whose scenario() is the one in ../repro.py; back-probe.html is back.html as it was then.

- repro-main-nextpage2.*: the issue's route as written (back.html?nostore, Cache-Control: no-store, 2 s), next
  page page2.html. Every back printed url=S, but the server saw S once: Chrome restored it from its back/forward
  cache, so this did not exercise the issue.
- variants-nextpage2.*: the same with an unload handler, a held Web Lock, a BroadcastChannel or a failed WebSocket
  on S. Only the WebSocket kept S out of the cache (2 GETs). page2.html's probe rewrites its text every second, so it
  is not the calm page the issue needs; the next page became back.html?next.
- calm-next-bfcache-probe.* (bfcache_probe.py): calm next page that sets a cookie. Chrome fetched S again (2 GETs) and
  main still printed url=S after 3.2 s. (The `v=plain-no-nostore` row also holds `nostore`, so it was slow too.)
