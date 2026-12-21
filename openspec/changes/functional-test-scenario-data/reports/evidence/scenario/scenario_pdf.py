"""Writes the PDFs of the scenario (standard library only): one page and one bookmark per topic.
Usage: scenario_pdf.py <output-dir>   (writes <subject>/<document>.pdf for every document of scenario_content.CONTENT)"""
import sys, textwrap
from pathlib import Path
from scenario_content import CONTENT


def esc(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build(pages: list[tuple[str, str]]) -> bytes:
    n = len(pages)
    # objects: 1 catalog, 2 pages, 3 font, 4 bold font, 5 outlines, then per page: page, content; then per page: outline item
    first_page = 6
    page_ids = [first_page + 2 * i for i in range(n)]
    item_ids = [first_page + 2 * n + i for i in range(n)]
    objs: dict[int, bytes] = {}
    objs[1] = f"<< /Type /Catalog /Pages 2 0 R /Outlines 5 0 R /PageMode /UseOutlines >>".encode()
    objs[2] = ("<< /Type /Pages /Kids [" + " ".join(f"{p} 0 R" for p in page_ids) + f"] /Count {n} >>").encode()
    objs[3] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    objs[4] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"
    objs[5] = f"<< /Type /Outlines /First {item_ids[0]} 0 R /Last {item_ids[-1]} 0 R /Count {n} >>".encode()
    for i, (title, body) in enumerate(pages):
        lines = textwrap.wrap(body, 88)
        stream = ["BT /F2 16 Tf 40 740 Td (" + esc(title) + ") Tj ET", "BT /F1 11 Tf 15 TL 40 705 Td"]
        stream += ["(" + esc(line) + ") '" for line in lines]
        stream.append("ET")
        data = "\n".join(stream).encode("latin-1")
        objs[page_ids[i]] = f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {page_ids[i] + 1} 0 R >>".encode()
        objs[page_ids[i] + 1] = b"<< /Length " + str(len(data)).encode() + b" >>\nstream\n" + data + b"\nendstream"
        prev = f" /Prev {item_ids[i - 1]} 0 R" if i else ""
        nxt = f" /Next {item_ids[i + 1]} 0 R" if i < n - 1 else ""
        objs[item_ids[i]] = f"<< /Title ({esc(title)}) /Parent 5 0 R{prev}{nxt} /Dest [{page_ids[i]} 0 R /Fit] >>".encode()
    out = bytearray(b"%PDF-1.4\n")
    offsets = {}
    for num in sorted(objs):
        offsets[num] = len(out)
        out += f"{num} 0 obj\n".encode() + objs[num] + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {max(objs) + 1}\n".encode() + b"0000000000 65535 f \n"
    for num in range(1, max(objs) + 1):
        out += f"{offsets[num]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {max(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


if __name__ == "__main__":
    target = Path(sys.argv[1])
    for subject, docs in CONTENT.items():
        folder = target / subject.replace(" ", "-")
        folder.mkdir(parents=True, exist_ok=True)
        for name, pages in docs.items():
            (folder / name).write_bytes(build(pages))
            print("wrote", folder.name, name, len(pages), "pages")
