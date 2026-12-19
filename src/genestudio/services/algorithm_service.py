"""Algorithm service - the only legal path from upper tiers to ``algorithms/``.

``algorithms/`` is a pure-compute leaf; UI viewmodels and other services must
never import it directly (topology contract). This service exposes the
operations the presentation layer needs as named methods.
"""

from __future__ import annotations

from typing import Any

from genestudio.algorithms import (
    approximate_match,
    boyer_moore,
    overlap_graph,
    suffix_array,
)


class AlgorithmService:
    """Façade over the pure algorithm modules."""

    # -- Pattern matching -------------------------------------------------

    def execute_pattern_search(
        self,
        algorithm_id: str,
        text: str,
        pattern: str,
        parameters: dict[str, Any] | None = None,
    ) -> list[int]:
        """Execute a pattern-matching algorithm and return match positions."""
        parameters = parameters or {}

        if algorithm_id == 'boyer_moore_bad_char':
            return boyer_moore.boyer_moore_bad_char(text, pattern)
        if algorithm_id == 'boyer_moore_good_suffix':
            return boyer_moore.boyer_moore_good_suffix(text, pattern)
        if algorithm_id == 'suffix_array':
            return self._suffix_array_search(
                text, pattern, suffix_array.build_suffix_array(text)
            )
        if algorithm_id == 'kmp':
            return self._kmp_search(text, pattern)
        if algorithm_id == 'naive':
            return self._naive_search(text, pattern)
        if algorithm_id == 'approximate':
            return approximate_match.find_approximate_matches(
                text,
                pattern,
                max_dist=parameters.get('max_distance', 1),
                method=parameters.get('distance_type', 'edit'),
            )
        raise ValueError(f"Unknown algorithm: {algorithm_id}")

    @staticmethod
    def _suffix_array_search(text: str, pattern: str, sa: list[int]) -> list[int]:
        """Search using suffix array (binary search)."""
        matches = []
        n = len(text)
        m = len(pattern)

        left, right = 0, len(sa) - 1
        while left <= right:
            mid = (left + right) // 2
            suffix_start = sa[mid]
            suffix = text[suffix_start:] if suffix_start + m > n else text[suffix_start:suffix_start + m]

            if suffix == pattern:
                matches.append(suffix_start)
                i = mid - 1
                while i >= 0:
                    s = sa[i]
                    if s + m <= n and text[s:s + m] == pattern:
                        matches.append(s)
                        i -= 1
                    else:
                        break
                i = mid + 1
                while i < len(sa):
                    s = sa[i]
                    if s + m <= n and text[s:s + m] == pattern:
                        matches.append(s)
                        i += 1
                    else:
                        break
                break
            if suffix < pattern:
                left = mid + 1
            else:
                right = mid - 1

        return sorted(matches)

    @staticmethod
    def _kmp_search(text: str, pattern: str) -> list[int]:
        """KMP pattern matching algorithm."""
        def compute_lps(p: str) -> list[int]:
            m = len(p)
            lps = [0] * m
            length = 0
            i = 1
            while i < m:
                if p[i] == p[length]:
                    length += 1
                    lps[i] = length
                    i += 1
                elif length != 0:
                    length = lps[length - 1]
                else:
                    lps[i] = 0
                    i += 1
            return lps

        matches: list[int] = []
        n, m = len(text), len(pattern)
        if m == 0:
            return matches

        lps = compute_lps(pattern)
        i = j = 0
        while i < n:
            if pattern[j] == text[i]:
                i += 1
                j += 1
            if j == m:
                matches.append(i - j)
                j = lps[j - 1]
            elif i < n and pattern[j] != text[i]:
                if j != 0:
                    j = lps[j - 1]
                else:
                    i += 1
        return matches

    @staticmethod
    def _naive_search(text: str, pattern: str) -> list[int]:
        """Naive pattern matching algorithm."""
        m = len(pattern)
        return [i for i in range(len(text) - m + 1) if text[i:i + m] == pattern]

    # -- Overlap graphs --------------------------------------------------

    def build_overlap_graph(self, sequences: list[str], min_overlap: int) -> dict[int, list[int]]:
        """Build an overlap graph adjacency structure for sequences."""
        return overlap_graph.build_overlap_graph(sequences, min_overlap)

    def find_overlap_length(self, seq1: str, seq2: str, min_overlap: int) -> int:
        """Return the overlap length between two sequences."""
        return overlap_graph.find_overlap(seq1, seq2, min_overlap)


__all__ = ["AlgorithmService"]
