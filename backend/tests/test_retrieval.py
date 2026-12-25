from app.parsing import Chunk
from app.retrieval import keyword_weight, rank_chunks, tokenize

CHUNKS = [
    Chunk(1, "The parties agree to cooperate. Supplier shall deliver products on time."),
    Chunk(2, "LIMITATION OF LIABILITY. In no event shall aggregate liability exceed fees paid."),
    Chunk(3, "Supplier is liable for its own negligence."),
]
KEYWORDS = ["limitation of liability", "aggregate liability", "in no event", "liable"]


def test_tokenize_lowercases_and_strips_punctuation():
    assert tokenize("In no event, SHALL!") == ["in", "no", "event", "shall"]


def test_phrases_weigh_double():
    assert keyword_weight("aggregate liability") == 2
    assert keyword_weight("liable") == 1


def test_best_chunk_ranks_first_and_non_matching_chunks_are_dropped():
    ranked = rank_chunks(CHUNKS, KEYWORDS)
    assert [c.page_no for c in ranked] == [2, 3]


def test_no_keyword_hit_returns_nothing():
    assert rank_chunks(CHUNKS, ["governing law"]) == []


def test_top_k_limits_results():
    assert len(rank_chunks(CHUNKS, KEYWORDS, top_k=1)) == 1


def test_phrase_matching_tolerates_line_breaks():
    chunk = Chunk(1, "Each party's aggregate\nliability is capped.")
    assert rank_chunks([chunk], ["aggregate liability"]) == [chunk]
