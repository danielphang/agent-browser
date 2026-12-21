"""#327 r1 verifier: write www-extra/tall.png (600x4000, grey) and www-extra/long.txt (400 lines), documents Chrome
shows with its own markup (an image document and a text document), for repro2.sh."""
import struct, zlib, pathlib
out = pathlib.Path(__file__).parent / "www-extra"
w, h = 600, 4000
raw = b"".join(b"\x00" + bytes([200, 200, 200]) * w for _ in range(h))
chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
(out / "tall.png").write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                               + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
(out / "long.txt").write_text("".join(f"line {i}\n" for i in range(1, 401)))
