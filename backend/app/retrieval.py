"""The "locate" step: find the few passages worth sending to the AI.

BM25 (the classic search-engine ranking) over the playbook keywords, plus a bonus for
exact phrase matches. A chunk only qualifies if at least one keyword phrase appears in
it; when nothing qualifies, the clause is reported missing without spending an AI call.

Why not embeddings / Azure AI Search for v1 (ADR-09): ten clause types with curated
keywords don't need a vector index, BM25 is free and deterministic, and the evaluation
harness can measure whether recall is good enough before adding infrastructure.
"""

import math
import re
from collections import Counter

from .parsing import Chunk

_TOKEN = re.compile(r"[a-z0-9]+")
K1, B = 1.5, 0.75
PHRASE_BONUS = 2.0


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def phrase_pattern(keyword: str) -> re.Pattern:
    # \b-delimited, flexible whitespace, case-insensitive.
    words = [re.escape(w) for w in keyword.split()]
    return re.compile(r"\b" + r"\s+".join(words) + r"\b", re.IGNORECASE)


def keyword_weight(keyword: str) -> int:
    """Multi-word phrases are more specific than single words, so they count double."""
    return 2 if len(keyword.split()) > 1 else 1


def rank_chunks(chunks: list[Chunk], keywords: list[str], top_k: int = 3) -> list[Chunk]:
    if not chunks or not keywords:
        return []
    patterns = [(phrase_pattern(k), keyword_weight(k)) for k in keywords]
    query_terms = set(tokenize(" ".join(keywords)))

    docs = [Counter(tokenize(c.text)) for c in chunks]
    lengths = [sum(d.values()) for d in docs]
    avg_len = (sum(lengths) / len(lengths)) or 1.0
    n = len(chunks)
    idf = {}
    for term in query_terms:
        df = sum(1 for d in docs if term in d)
        idf[term] = math.log((n - df + 0.5) / (df + 0.5) + 1)

    scored = []
    for i, (chunk, doc, length) in enumerate(zip(chunks, docs, lengths)):
        phrase_hits = sum(len(p.findall(chunk.text)) * w for p, w in patterns)
        if phrase_hits == 0:
            continue
        bm25 = 0.0
        for term in query_terms:
            tf = doc.get(term, 0)
            if tf:
                bm25 += idf[term] * tf * (K1 + 1) / (tf + K1 * (1 - B + B * length / avg_len))
        scored.append((bm25 + PHRASE_BONUS * phrase_hits, i, chunk))
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [c for _, _, c in scored[:top_k]]
