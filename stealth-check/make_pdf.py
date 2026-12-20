"""Write www/doc.pdf: a two-page text PDF, one known sentence per page, for the PDF viewer spike (#364).

    python3 stealth-check/make_pdf.py

Standard library only. The output is the same on every run; commit it with any change to PAGES.
"""
from pathlib import Path

PAGES = ["The first page of the abx PDF fixture.", "The second page holds 4217 blue kiwis."]
TITLE = "abx PDF fixture"
OUT = Path(__file__).with_name("www") / "doc.pdf"


def pdf(pages, title):
    """PDF 1.4 bytes: catalog 1, page tree 2, font 3, then each page and its content stream, then the info dict."""
    kids = [4 + 2 * i for i in range(len(pages))]
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(pages)} >>",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    for kid, text in zip(kids, pages):
        stream = f"BT /F1 18 Tf 72 720 Td ({text}) Tj ET"
        objs += [f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> "
                 f"/Contents {kid + 1} 0 R >>",
                 f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream"]
    objs.append(f"<< /Title ({title}) >>")
    out, offsets = "%PDF-1.4\n", []
    for n, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info {len(objs)} 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("ascii")


if __name__ == "__main__":
    OUT.write_bytes(pdf(PAGES, TITLE))
    print(OUT)
