"""Turns an uploaded file into page-tagged text, then into searchable chunks.

- PDF:  pypdf (digital PDFs). Scanned PDFs have no text layer; those go to OCR (ocr.py).
- DOCX: read straight from the document XML (no extra dependency). Page numbers come
        from explicit page breaks and the page breaks Word recorded when it last saved.
- TXT:  CUAD ships every contract as .txt. Form-feed characters mark page breaks.
"""

import io
import zipfile
from dataclasses import dataclass
from xml.etree import ElementTree

from pypdf import PdfReader
from pypdf.errors import PdfReadError

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}
CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


class UnsupportedFileType(ValueError):
    pass


class DocumentParseError(ValueError):
    pass


@dataclass
class Page:
    page_no: int
    text: str


@dataclass
class Chunk:
    page_no: int
    text: str


def extension(filename: str) -> str:
    return "." + filename.rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""


def parse_document(filename: str, data: bytes) -> list[Page]:
    ext = extension(filename)
    if ext == ".pdf":
        return _parse_pdf(data)
    if ext == ".docx":
        return _parse_docx(data)
    if ext == ".txt":
        text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
        return [Page(i + 1, part) for i, part in enumerate(text.split("\f"))]
    raise UnsupportedFileType(f"Unsupported file type '{ext or filename}'. Upload a PDF, DOCX, or TXT file.")


def _parse_pdf(data: bytes) -> list[Page]:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise DocumentParseError("Password-protected PDFs are not supported.")
        return [Page(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
    except PdfReadError as exc:
        raise DocumentParseError(f"Could not read the PDF: {exc}") from exc


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _parse_docx(data: bytes) -> list[Page]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            root = ElementTree.fromstring(zf.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
        raise DocumentParseError("Could not read the DOCX file. Re-save it from Word and try again.") from exc

    pages: list[list[str]] = [[]]
    for para in root.iter(f"{_W}p"):
        line: list[str] = []
        for node in para.iter():
            tag = node.tag
            if tag == f"{_W}t":
                line.append(node.text or "")
            elif tag == f"{_W}tab":
                line.append("\t")
            elif (tag == f"{_W}br" and node.get(f"{_W}type") == "page") or tag == f"{_W}lastRenderedPageBreak":
                # Start a new page, unless the current one is still empty (Word often records
                # an explicit break and a rendered break at the same spot).
                if line or any(text.strip() for text in pages[-1]):
                    pages[-1].append("".join(line))
                    line = []
                    pages.append([])
            elif tag == f"{_W}br":
                line.append("\n")
        pages[-1].append("".join(line))
    texts = ["\n".join(lines).strip("\n") for lines in pages]
    return [Page(i + 1, text) for i, text in enumerate(texts)]


def chunk_pages(pages: list[Page], size: int = 3000, overlap: int = 300) -> list[Chunk]:
    """Split each page into overlapping windows of about `size` characters.

    Overlap stops a clause that straddles a window boundary from being cut in half.
    """
    chunks: list[Chunk] = []
    step = size - overlap
    for page in pages:
        text = page.text.strip()
        for start in range(0, max(len(text), 1), step):
            piece = text[start : start + size]
            if piece.strip():
                chunks.append(Chunk(page.page_no, piece))
            if start + size >= len(text):
                break
    return chunks
