"""Hallucination guardrail (project document, Section 12.1, step 5).

The LLM must quote the clause word for word. We confirm the quote actually
appears in the contract. If it doesn't, the extraction is rejected and the
clause is marked "Needs human check" instead of being trusted.
"""

import re

from .parsing import Page

_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', " ": " "})


def normalize(text: str) -> str:
    """Ignore differences that don't change meaning: whitespace, line breaks, curly quotes."""
    return re.sub(r"\s+", " ", text.translate(_QUOTES)).strip()


def locate_verbatim(quote: str, pages: list[Page]) -> int | None:
    """Return the page number where `quote` starts, or None if it isn't in the document."""
    needle = normalize(quote)
    if len(needle) < 20:  # too short to be a meaningful clause quote
        return None

    # Join pages so a clause that runs across a page break still matches,
    # while remembering where each page starts.
    starts: list[tuple[int, int]] = []
    parts: list[str] = []
    offset = 0
    for page in pages:
        norm = normalize(page.text)
        starts.append((offset, page.page_no))
        parts.append(norm)
        offset += len(norm) + 1
    haystack = " ".join(parts)

    index = haystack.find(needle)
    if index == -1:
        return None
    page_no = starts[0][1]
    for start, number in starts:
        if start <= index:
            page_no = number
    return page_no
