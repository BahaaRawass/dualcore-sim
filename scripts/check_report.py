"""Render final PDF pages and check text bounds; inspect PNGs after this command."""
from pathlib import Path
import json

import pymupdf
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = ROOT / "tmp" / "pdfs" / "report"
    target.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open(ROOT / "output" / "pdf" / "technical_report.pdf")
    failures = []
    page_info = []
    for index, page in enumerate(document):
        text = page.get_text()
        if len(text.strip()) < 100:
            failures.append(f"page {index + 1}: unexpectedly little text")
        for word in page.get_text("words"):
            x0, y0, x1, y1 = word[:4]
            if x0 < 20 or y0 < 10 or x1 > page.rect.width - 20 or y1 > page.rect.height - 10:
                failures.append(f"page {index + 1}: text outside safe page bounds: {word[4]}")
        page.get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4)).save(str(target / f"page-{index + 1:02}.png"))
        page_info.append({"page": index + 1, "characters": len(text)})
    for first in range(0, len(document), 4):
        sheet = Image.new("RGB", (1000, 1460), "#dce4ea")
        draw = ImageDraw.Draw(sheet)
        for offset in range(min(4, len(document) - first)):
            picture = Image.open(target / f"page-{first + offset + 1:02}.png")
            picture.thumbnail((480, 680))
            x, y = (offset % 2) * 500 + 10, (offset // 2) * 730 + 30
            sheet.paste(picture, (x, y))
            draw.text((x, y - 20), f"Page {first + offset + 1}", fill="black")
        sheet.save(target / f"contact-{first // 4 + 1}.png")
    report = {"pages": len(document), "page_info": page_info, "bounds_errors": failures,
              "rendered_pages": "tmp/pdfs/report/", "note": "Visual review must inspect the rendered pages; bounds alone do not prove layout quality."}
    (ROOT / "results" / "pdf_checks.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered {len(document)} pages; {len(failures)} text-bound errors.")
    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
