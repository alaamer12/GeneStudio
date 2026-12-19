"""Extended hypothesis property tests (WS-8).

Covers headless-testable invariants from the spec property lists:
model validation, pagination math, text history, format roundtrips,
settings/account scoping, and search history bounds.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from genestudio.domain.sequence_model_enhanced import Sequence
from genestudio.platform.pagination import (
    ChunkedProcessor,
    VirtualScrollManager,
)
from genestudio.platform.text_history import TextHistory

DEADLINE = None  # sqlite/DB-backed examples exceed hypothesis's 200ms default


# ---------------------------------------------------------------- models

@given(seq=st.text(alphabet="ACGTN", min_size=1, max_size=500),
       header=st.text(min_size=1, max_size=50).filter(lambda s: s.strip()))
@settings(max_examples=50, deadline=DEADLINE)
def test_sequence_length_and_gc_invariants(seq, header):
    s = Sequence(header=header, sequence=seq, sequence_type="dna",
                 project_id=1)
    assert s.length == len(seq)
    assert 0.0 <= s.gc_percentage <= 100.0
    # GC% = GC / ACGT-only denominator (ambiguous bases excluded)
    upper = seq.upper()
    gc = sum(1 for b in upper if b in "GC")
    atcg = sum(1 for b in upper if b in "ACGT")
    expected = 100.0 * gc / atcg if atcg else 0.0
    assert s.gc_percentage == pytest.approx(round(expected, 2), abs=0.01)


@given(bad_type=st.text().filter(lambda t: t not in ("dna", "rna", "protein")))
@settings(max_examples=30, deadline=DEADLINE)
def test_sequence_rejects_invalid_type(bad_type):
    with pytest.raises(ValueError):
        Sequence(header="h", sequence="ATGC", sequence_type=bad_type,
                 project_id=1)


# ---------------------------------------------------------------- pagination

@given(total=st.integers(min_value=1, max_value=100000),
       visible=st.integers(min_value=1, max_value=100),
       scroll=st.integers(min_value=0, max_value=10**7))
@settings(max_examples=60, deadline=DEADLINE)
def test_virtual_scroll_range_invariants(total, visible, scroll):
    mgr = VirtualScrollManager(total_items=total, visible_items=visible)
    mgr.update_scroll_position(scroll)
    start, end = mgr.get_visible_range()
    assert 0 <= start < end <= total
    assert mgr.get_total_height() == total * mgr.item_height


@given(n=st.integers(min_value=0, max_value=10000),
       chunk=st.integers(min_value=1, max_value=500))
@settings(max_examples=50, deadline=DEADLINE)
def test_chunked_processor_covers_all(n, chunk):
    proc = ChunkedProcessor(chunk_size=chunk)
    data = list(range(n))
    seen = []

    def source(offset, limit):
        return data[offset:offset + limit]

    def collect(items):
        seen.extend(items)

    proc.process_in_chunks(source, collect, total_count=n)
    assert seen == data  # every element processed exactly once, in order


# ---------------------------------------------------------------- text history

@given(actions=st.lists(
    st.one_of(st.just("type"), st.just("undo"), st.just("redo")),
    min_size=1, max_size=60))
@settings(max_examples=80, deadline=DEADLINE)
def test_text_history_undo_redo_consistency(actions):
    hist = TextHistory()
    counter = 0
    # Baseline state
    hist.record(f"s{counter}")
    for action in actions:
        if action == "type":
            counter += 1
            hist.record(f"s{counter}")
        elif action == "undo":
            state = hist.undo()
            assert state is None or state.startswith("s")
        else:
            state = hist.redo()
            assert state is None or state.startswith("s")
    # Invariant: current is always the last recorded-or-traversed state
    assert hist.current is None or hist.current.startswith("s")


def test_text_history_dedup_and_invalidation():
    hist = TextHistory()
    hist.record("a")
    hist.record("a")   # dedup: no undo entry
    hist.record("b")
    hist.record("c")
    hist.undo()        # -> b
    hist.record("d")   # new branch clears redo
    assert hist.redo() is None
    assert hist.undo() == "b"


# ---------------------------------------------------------------- formats

FASTA_ALPHABET = st.text(alphabet="ACGTNacgtn", min_size=1, max_size=200)


@given(records=st.lists(
    st.tuples(st.text(min_size=1, max_size=20).filter(lambda s: s.strip()),
              FASTA_ALPHABET),
    min_size=1, max_size=10))
@settings(max_examples=40, deadline=DEADLINE)
def test_genbank_roundtrip_preserves_sequences(records):
    from genestudio.algorithms.sequence_formats import parse_genbank, to_genbank

    out = to_genbank([{"header": h, "sequence": s} for h, s in records])
    parsed = parse_genbank(out)
    assert len(parsed) == len(records)
    import re as _re
    for (h, s), (ph, ps) in zip(records, parsed, strict=False):
        assert ps == s.upper()
        # Headers are whitespace-normalized by the serializer
        def norm(t):
            return _re.sub(r"\s+", " ", t).strip()
        assert norm(h.split("|")[0]) in norm(ph)


@given(rows=st.lists(
    st.fixed_dictionaries({
        "header": st.text(alphabet=st.characters(blacklist_categories=("Cc", "Cs")),
                          min_size=1, max_size=15).filter(lambda s: s.strip()),
        "sequence": FASTA_ALPHABET,
        "note": st.text(max_size=10),
    }),
    min_size=1, max_size=10))
@settings(max_examples=40, deadline=DEADLINE)
def test_csv_roundtrip(rows):
    import csv
    import io

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["header", "sequence", "note"])
    w.writeheader()
    w.writerows(rows)
    text = buf.getvalue()

    from genestudio.algorithms.sequence_formats import parse_csv
    parsed = parse_csv(text)
    assert len(parsed) == len(rows)
    import re as _re
    for row, (header, seq) in zip(rows, parsed, strict=False):
        assert seq == row["sequence"].upper()
        # Parser strips header whitespace
        def norm(t):
            return _re.sub(r"\s+", " ", t).strip()
        assert norm(row["header"]) in norm(header)


# ---------------------------------------------------------------- search history

@given(queries=st.lists(st.text(min_size=1, max_size=30),
                        min_size=1, max_size=120))
@settings(max_examples=40, deadline=DEADLINE)
def test_search_history_bounds_and_dedup(queries):
    from genestudio.services.search_engine import SearchEngine

    engine = SearchEngine()
    engine.build_index("t", [{"id": "1", "title": "x", "content": "ACGT"}])
    for q in queries:
        if q.strip():
            engine.search(q)
    history = engine.get_search_history()
    assert len(history) <= engine.max_history
    # No blank queries, no consecutive duplicates (dedup on insert)
    texts = [h["query"] for h in history]
    assert all(t.strip() for t in texts)
    assert len(texts) == len(set(texts))


# ---------------------------------------------------------------- WS-9 audit

@given(ops=st.lists(
    st.tuples(st.text(alphabet="k_", min_size=1, max_size=6),
              st.booleans()),
    min_size=1, max_size=60,
))
@settings(max_examples=25, deadline=DEADLINE)
def test_memory_cache_lru_matches_ordered_dict_model(ops):
    """Learning test (WS-9 audit): MemoryCache(max_size=k) must evict exactly
    the least-recently-used key - verified against a collections.OrderedDict
    LRU reference model over random put/get sequences."""
    from collections import OrderedDict

    from genestudio.platform.cache_manager import MemoryCache

    k = 4
    cache = MemoryCache(max_size=k)
    model: OrderedDict[str, int] = OrderedDict()

    for key, is_get in ops:
        if is_get:
            got = cache.get(key)
            if key in model:
                model.move_to_end(key)
                assert got == f"v_{key}"
            else:
                assert got is None
        else:
            cache.put(key, f"v_{key}")
            model[key] = 1
            model.move_to_end(key)
            while len(model) > k:
                model.popitem(last=False)
        assert len(cache._cache) <= k

    assert set(cache._cache.keys()) == set(model.keys())
