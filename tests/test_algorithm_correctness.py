"""Correctness property tests for the algorithms/ tier.

These are *learning tests*: every algorithm is checked against an independent
naive reference implementation over hypothesis-generated inputs, so future
changes that break correctness fail loudly. See docs/algorithms/VERIFICATION.md
for the audit trail and known semantic caveats.
"""

from __future__ import annotations

from functools import cache

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from genestudio.algorithms import (
    approximate_match,
    boyer_moore,
    fasta_reader,
    overlap_graph,
    sequence_ops,
    suffix_array,
    translation,
)
from genestudio.services.algorithm_service import AlgorithmService

DNA = st.text(alphabet="ACGT", min_size=0, max_size=60)
DNA_PAT = st.text(alphabet="ACGT", min_size=1, max_size=12)


def naive_find_all(text: str, pattern: str) -> list[int]:
    """Reference: brute-force scan for all occurrences."""
    if not pattern or len(pattern) > len(text):
        return []
    return [i for i in range(len(text) - len(pattern) + 1) if text.startswith(pattern, i)]


def ref_edit_distance(a: str, b: str) -> int:
    """Independent reference: memoized recursion (different code path than DP table)."""
    @cache
    def d(i: int, j: int) -> int:
        if i == len(a):
            return len(b) - j
        if j == len(b):
            return len(a) - i
        return min(
            d(i + 1, j) + 1,
            d(i, j + 1) + 1,
            d(i + 1, j + 1) + (a[i] != b[j]),
        )

    return d(0, 0)


def ref_approx_matches(text: str, pattern: str, max_dist: int) -> set[int]:
    """Independent reference: enumerate every start position and every window
    length, keep starts where ANY substring is within max_dist."""
    starts = set()
    n, _m = len(text), len(pattern)
    for i in range(n):
        for w in range(1, n - i + 1):
            if ref_edit_distance(text[i:i + w], pattern) <= max_dist:
                starts.add(i)
                break
    return starts


class TestBoyerMooreCorrectness:
    @given(text=DNA, pattern=DNA_PAT)
    @settings(max_examples=200, deadline=None)
    def test_bad_char_matches_naive(self, text, pattern):
        assert boyer_moore.boyer_moore_bad_char(text, pattern) == naive_find_all(text, pattern)

    @given(text=DNA, pattern=DNA_PAT)
    @settings(max_examples=200, deadline=None)
    def test_good_suffix_matches_naive(self, text, pattern):
        assert boyer_moore.boyer_moore_good_suffix(text, pattern) == naive_find_all(text, pattern)

    @given(text=st.text(min_size=0, max_size=40), pattern=st.text(min_size=1, max_size=10))
    @settings(max_examples=200, deadline=None)
    def test_both_algorithms_arbitrary_alphabet(self, text, pattern):
        """Correctness must not depend on the alphabet being DNA."""
        expected = naive_find_all(text, pattern)
        assert boyer_moore.boyer_moore_bad_char(text, pattern) == expected
        assert boyer_moore.boyer_moore_good_suffix(text, pattern) == expected

    @given(text=DNA, pattern=DNA_PAT)
    @settings(max_examples=100, deadline=None)
    def test_service_dispatch_matches_direct(self, text, pattern):
        svc = AlgorithmService()
        for algo in ("boyer_moore_bad_char", "boyer_moore_good_suffix", "kmp", "naive"):
            assert svc.execute_pattern_search(algo, text, pattern, {}) == naive_find_all(text, pattern)


class TestSuffixArrayCorrectness:
    @given(text=st.text(min_size=0, max_size=40))
    @settings(max_examples=200, deadline=None)
    def test_suffix_array_is_sorted_permutation(self, text):
        sa = suffix_array.build_suffix_array(text)
        n = len(text)
        assert sorted(sa) == list(range(n))
        for i in range(n - 1):
            assert text[sa[i]:] <= text[sa[i + 1]:]

    @given(text=st.text(min_size=0, max_size=40))
    @settings(max_examples=100, deadline=None)
    def test_inverse_roundtrip(self, text):
        sa = suffix_array.build_suffix_array(text)
        isa = suffix_array.inverse_suffix_array(sa)
        for i in range(len(sa)):
            assert isa[sa[i]] == i

    @given(text=st.text(min_size=1, max_size=30), pattern=DNA_PAT)
    @settings(max_examples=100, deadline=None)
    def test_service_suffix_array_search(self, text, pattern):
        svc = AlgorithmService()
        assert svc.execute_pattern_search("suffix_array", text, pattern, {}) == naive_find_all(text, pattern)


class TestApproximateMatchCorrectness:
    @given(a=st.text(max_size=12), b=st.text(max_size=12))
    @settings(max_examples=200, deadline=None)
    def test_edit_distance_matches_reference(self, a, b):
        assert approximate_match.edit_distance(a, b) == ref_edit_distance(a, b)

    @given(s1=st.text(max_size=10), s2=st.text(max_size=10))
    @settings(max_examples=100, deadline=None)
    def test_hamming_distance(self, s1, s2):
        if len(s1) != len(s2):
            with pytest.raises(ValueError):
                approximate_match.hamming_distance(s1, s2)
        else:
            expected = sum(c1 != c2 for c1, c2 in zip(s1, s2, strict=False))
            assert approximate_match.hamming_distance(s1, s2) == expected

    @given(
        text=st.text(alphabet="ACGT", min_size=5, max_size=25),
        pattern=st.text(alphabet="ACGT", min_size=2, max_size=8),
        max_dist=st.integers(min_value=0, max_value=2),
    )
    @settings(max_examples=60, deadline=None)
    def test_find_approximate_matches_edit(self, text, pattern, max_dist):
        result = set(approximate_match.find_approximate_matches(text, pattern, max_dist, method="edit"))
        assert result == ref_approx_matches(text, pattern, max_dist)


class TestOverlapGraphCorrectness:
    @given(
        seqs=st.lists(DNA, min_size=2, max_size=5),
        min_overlap=st.integers(min_value=1, max_value=8),
    )
    @settings(max_examples=150, deadline=None)
    def test_find_overlap_is_maximal(self, seqs, min_overlap):
        """Returned overlap must be the LONGEST valid suffix-prefix match."""
        for s1 in seqs:
            for s2 in seqs:
                got = overlap_graph.find_overlap(s1, s2, min_overlap)
                max_possible = min(len(s1), len(s2))
                # spec: the longest l in [min_overlap, max_possible] with
                # s1 suffix == s2 prefix, else 0
                expected = 0
                for ov in range(max_possible, min_overlap - 1, -1):
                    if s1[-ov:] == s2[:ov]:
                        expected = ov
                        break
                assert got == expected, f"find_overlap({s1!r},{s2!r},{min_overlap}) = {got}, expected {expected}"

    @given(
        seqs=st.lists(st.text(alphabet="ACGT", min_size=3, max_size=15), min_size=2, max_size=4),
        min_overlap=st.integers(min_value=2, max_value=6),
    )
    @settings(max_examples=100, deadline=None)
    def test_graph_edges_match_pairwise(self, seqs, min_overlap):
        graph = overlap_graph.build_overlap_graph(seqs, min_overlap)
        for i in range(len(seqs)):
            for j in range(len(seqs)):
                expected = i != j and overlap_graph.find_overlap(seqs[i], seqs[j], min_overlap) >= min_overlap
                assert (j in graph[i]) == expected


class TestSequenceOpsCorrectness:
    @given(seq=st.text(alphabet="ACGTacgt", min_size=0, max_size=60))
    @settings(max_examples=150, deadline=None)
    def test_gc_percentage_bounds_and_value(self, seq):
        gc = sequence_ops.gc_percentage(seq)
        assert 0.0 <= gc <= 1.0
        if seq:
            expected = sum(1 for c in seq.upper() if c in "GC") / len(seq)
            assert gc == pytest.approx(expected)

    @given(seq=DNA)
    @settings(max_examples=150, deadline=None)
    def test_reverse_complement_involution(self, seq):
        assert sequence_ops.reverse_complement(sequence_ops.reverse_complement(seq)) == seq.upper()
        # complement then reverse == reverse then complement
        assert sequence_ops.reverse_complement(seq) == sequence_ops.reverse(sequence_ops.complement(seq))

    @given(seq=DNA)
    @settings(max_examples=100, deadline=None)
    def test_complement_preserves_unknown_bases(self, seq):
        comp = sequence_ops.complement(seq)
        assert len(comp) == len(seq)
        for orig, c in zip(seq.upper(), comp, strict=False):
            expected = {"A": "T", "T": "A", "C": "G", "G": "C"}.get(orig, orig)
            assert c == expected


class TestTranslationCorrectness:
    @given(dna=st.text(alphabet="ACGT", min_size=0, max_size=60))
    @settings(max_examples=150, deadline=None)
    def test_translate_structure(self, dna):
        protein = translation.translate(dna)
        assert len(protein) == len(dna) // 3
        valid_aa = set(translation.CODON_TABLE.values()) | {"X"}
        assert all(a in valid_aa for a in protein)

    @given(dna=st.text(alphabet="ACGT", min_size=3, max_size=30))
    @settings(max_examples=100, deadline=None)
    def test_translate_consistency_with_table(self, dna):
        protein = translation.translate(dna)
        expected = "".join(
            translation.CODON_TABLE.get(dna.upper()[i:i + 3], "X")
            for i in range(0, len(dna) - 2, 3)
        )
        assert protein == expected

    def test_codon_table_integrity(self):
        """The table must contain exactly the 64 sense/stop codons, once each."""
        import itertools

        all_codons = {"".join(p) for p in itertools.product("ACGT", repeat=3)}
        assert set(translation.CODON_TABLE.keys()) == all_codons
        # spot-check universally known assignments
        assert translation.CODON_TABLE["ATG"] == "M"
        assert translation.CODON_TABLE["TGG"] == "W"
        assert translation.CODON_TABLE["TAA"] == "*"
        assert translation.CODON_TABLE["TAG"] == "*"
        assert translation.CODON_TABLE["TGA"] == "*"
        # only ATG codes for Met, only TGG for Trp in the standard code
        assert [c for c, a in translation.CODON_TABLE.items() if a == "M"] == ["ATG"]
        assert [c for c, a in translation.CODON_TABLE.items() if a == "W"] == ["TGG"]
        assert sorted(c for c, a in translation.CODON_TABLE.items() if a == "*") == ["TAA", "TAG", "TGA"]


class TestFastaReaderCorrectness:
    def test_roundtrip_multiline_mixed_case(self, tmp_path):
        fasta = tmp_path / "seqs.fasta"
        fasta.write_text(
            ">seq one description\nacgt\nACGT\n>second\ntt\ngc\n",
            encoding="utf-8",
        )
        records = fasta_reader.read_fasta(str(fasta))
        assert records == [("seq one description", "ACGTACGT"), ("second", "TTGC")]

    def test_empty_file_raises(self, tmp_path):
        fasta = tmp_path / "empty.fasta"
        fasta.write_text("", encoding="utf-8")
        with pytest.raises(ValueError):
            fasta_reader.read_fasta(str(fasta))

    def test_invalid_base_raises(self, tmp_path):
        fasta = tmp_path / "bad.fasta"
        fasta.write_text(">x\nACGTNX\n", encoding="utf-8")
        with pytest.raises(ValueError):
            fasta_reader.read_fasta(str(fasta))
