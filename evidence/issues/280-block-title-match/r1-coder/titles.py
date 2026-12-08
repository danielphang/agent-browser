from abx import page

TITLES = [
    "mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow",
    "Git push: Access denied · Issue #42 · acme/tool",
    "Jury duty: Attention Required for all summoned residents",
    "Access Denied",
    "Access to this page has been denied.",
    "Access to this page has been denied",
    "Just a moment...",
    "Attention Required! | Cloudflare",
    "Access denied",
    "Access denied | shop.test used Cloudflare to restrict access",
    "Pardon Our Interruption",
    "Tee Times - Baylands Golf Links",
]
for t in TITLES:
    print(f"{page.detect_challenge(t, [])!r:<80} <- {t!r}")
