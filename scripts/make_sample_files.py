"""Create PDF and Word (.docx) copies of the TXT sample contracts, for trying every upload format.

Usage: .venv/bin/python scripts/make_sample_files.py
Writes samples/pdf/*.pdf and samples/docx/*.docx. A form feed in the TXT marks a page break.
"""

import io
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from fpdf import FPDF

REPO = Path(__file__).resolve().parents[1]
SAMPLES = REPO / "samples"

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def to_docx(text: str) -> bytes:
    paragraphs = []
    for page_index, page in enumerate(text.split("\f")):
        if page_index:
            paragraphs.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        for line in page.splitlines():
            bold = line.isupper() and line.strip() != ""
            run_props = "<w:rPr><w:b/></w:rPr>" if bold else ""
            paragraphs.append(f'<w:p><w:r>{run_props}<w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>')
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
        + "".join(paragraphs)
        + "</w:body></w:document>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES)
        zf.writestr("_rels/.rels", RELS)
        zf.writestr("word/document.xml", document)
    return buffer.getvalue()


def to_pdf(text: str) -> bytes:
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(auto=True, margin=18)
    for page in text.split("\f"):
        pdf.add_page()
        for line in page.splitlines():
            bold = line.isupper() and line.strip() != ""
            pdf.set_font("Helvetica", "B" if bold else "", 11)
            safe = line.replace("’", "'").encode("latin-1", "replace").decode("latin-1")
            pdf.multi_cell(0, 6, safe or " ", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def main() -> None:
    (SAMPLES / "pdf").mkdir(exist_ok=True)
    (SAMPLES / "docx").mkdir(exist_ok=True)
    for txt in sorted(SAMPLES.glob("*.txt")):
        text = txt.read_text()
        (SAMPLES / "pdf" / f"{txt.stem}.pdf").write_bytes(to_pdf(text))
        (SAMPLES / "docx" / f"{txt.stem}.docx").write_bytes(to_docx(text))
        print(f"{txt.name} -> pdf/{txt.stem}.pdf, docx/{txt.stem}.docx")


if __name__ == "__main__":
    main()
