"""#280 verifier: detect_challenge(title, []) on one abx tree, for the issue's titles plus edge titles the tests skip.
Usage: titles_probe.py <abx project dir>   (imports <dir>/abx/page.py; prints one row per title)"""
import sys

sys.path.insert(0, sys.argv[1])
from abx import page  # noqa: E402

TITLES = [
    # (group, title)
    ("issue:ordinary", "mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow"),
    ("issue:ordinary", "Git push: Access denied · Issue #42 · acme/tool"),
    ("issue:ordinary", "Jury duty: Attention Required for all summoned residents"),
    ("issue:block", "Access Denied"),
    ("issue:block", "Access to this page has been denied."),
    ("existing-test", "Just a moment..."),
    ("existing-test", "Attention Required! | Cloudflare"),
    ("existing-test", "Access denied"),
    ("existing-test", "Pardon Our Interruption"),
    ("existing-test", "Tee Times - Baylands Golf Links"),
    ("hunt:cf1020", "Access denied | www.shop.test used Cloudflare to restrict access"),
    ("hunt:case", "ACCESS DENIED"),
    ("hunt:case", "just a moment..."),
    ("hunt:no-dot", "Access to this page has been denied"),
    ("hunt:site-suffix", "Access Denied | Example Docs"),
    ("hunt:site-suffix", "Access denied | Troubleshooting sign-in | Example Help Center"),
    ("hunt:dash-suffix", "Access Denied - Example Shop"),
    ("hunt:attention", "Attention Required!"),
    ("hunt:unicode-ellipsis", "Just a moment…"),
    ("hunt:padded", "  Access Denied  "),
    ("hunt:nbsp", "Access Denied"),
    ("hunt:empty", ""),
]

for group, t in TITLES:
    print(f"{group:24} {page.detect_challenge(t, [])!r:60} <- {t!r}")
