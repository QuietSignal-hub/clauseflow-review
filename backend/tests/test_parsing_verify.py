import pytest
from conftest import make_docx, make_pdf

from app.parsing import DocumentParseError, Page, UnsupportedFileType, chunk_pages, parse_document
from app.verify import locate_verbatim

PAGES = [
    Page(1, "1. DEFINITIONS\nServices means the services described in each SOW."),
    Page(2, "9. LIMITATION OF LIABILITY\nIn no event shall Supplier's aggregate\nliability exceed the fees paid in the three (3) months preceding the claim."),
]


def test_txt_form_feed_splits_pages():
    pages = parse_document("c.txt", b"page one\fpage two")
    assert [(p.page_no, p.text) for p in pages] == [(1, "page one"), (2, "page two")]


def test_docx_text_and_explicit_page_break():
    pages = parse_document("c.docx", make_docx(["First clause text.", None, "Second page clause."]))
    assert [p.page_no for p in pages] == [1, 2]
    assert "First clause text." in pages[0].text
    assert "Second page clause." in pages[1].text


def test_pdf_pages():
    pages = parse_document("c.pdf", make_pdf(["Page one says hello.", "Governing law is Massachusetts."]))
    assert len(pages) == 2
    assert "Massachusetts" in pages[1].text


def test_unsupported_type_rejected():
    with pytest.raises(UnsupportedFileType):
        parse_document("contract.xlsx", b"...")


def test_corrupt_docx_rejected():
    with pytest.raises(DocumentParseError):
        parse_document("contract.docx", b"not a zip file")


def test_chunks_overlap_and_keep_page_numbers():
    long_page = Page(3, "word " * 2000)
    chunks = chunk_pages([long_page], size=3000, overlap=300)
    assert len(chunks) > 1
    assert all(c.page_no == 3 for c in chunks)


def test_verbatim_quote_found_despite_whitespace_and_curly_quotes():
    quote = "In no event shall Supplier’s aggregate liability exceed the fees paid"
    assert locate_verbatim(quote, PAGES) == 2


def test_fabricated_quote_rejected():
    quote = "In no event shall Supplier's aggregate liability exceed twelve months of fees"
    assert locate_verbatim(quote, PAGES) is None


def test_quote_too_short_rejected():
    assert locate_verbatim("liability", PAGES) is None


def test_quote_spanning_page_break_reports_first_page():
    quote = "described in each SOW. 9. LIMITATION OF LIABILITY"
    assert locate_verbatim(quote, PAGES) == 1
