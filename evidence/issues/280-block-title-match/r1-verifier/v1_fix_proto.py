import re
NEW = re.compile(r"Just a moment\.\.\.|Attention Required! \| Cloudflare|"
                 r"Access denied(?: \| .* used Cloudflare to restrict access)?|"
                 r"Access to this page has been denied\.?|Pardon Our Interruption", re.I)
for t, want in [("Access denied | www.shop.test used Cloudflare to restrict access", True), ("Access denied", True),
                ("Access Denied", True), ("Access to this page has been denied.", True), ("Just a moment...", True),
                ("Attention Required! | Cloudflare", True), ("Pardon Our Interruption", True),
                ("Access Denied | Example Docs", False),
                ("Access denied | Troubleshooting sign-in | Example Help Center", False),
                ("mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow", False),
                ("Git push: Access denied · Issue #42 · acme/tool", False),
                ("Jury duty: Attention Required for all summoned residents", False)]:
    got = bool(NEW.fullmatch(t))
    print("ok  " if got == want else "BAD ", got, repr(t))
