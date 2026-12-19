"""Reviewer probe: detect_challenge on edge titles, run against the tree given as argv[1] (its abx/ package)."""
import sys
sys.path.insert(0, sys.argv[1] + "/abx")
from abx import page
for t in ["Access to this page has been denied", "ACCESS DENIED", "access denied | shop.test used cloudflare to restrict access",
          "Access denied | a | b used Cloudflare to restrict access", "Access denied |  used Cloudflare to restrict access",
          "Just a moment…", "Just a moment... ", "Attention Required!", "Attention Required! | Cloudflare",
          "Pardon Our Interruption...", "Access Denied - Example Shop", ""]:
    print(f"{t!r:70} -> {page.detect_challenge(t, [])!r}")
