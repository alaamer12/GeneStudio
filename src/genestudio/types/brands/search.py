"""Tier 2 - search-domain brands.

Query text entering the search boundary. Policy: **reject** (empty
queries are rejected, not repaired).
"""

from __future__ import annotations

from typing import NewType

from genestudio.types.primitives import NonEmptyString, parse_non_empty_string

SearchQuery = NewType("SearchQuery", NonEmptyString)
SearchPattern = NewType("SearchPattern", NonEmptyString)


def parse_search_query(raw: str) -> SearchQuery:
    """Creation point: non-empty query text."""
    return SearchQuery(parse_non_empty_string(raw))


def parse_search_pattern(raw: str) -> SearchPattern:
    """Creation point: non-empty pattern text."""
    return SearchPattern(parse_non_empty_string(raw))


__all__ = [
    "SearchPattern",
    "SearchQuery",
    "parse_search_pattern",
    "parse_search_query",
]
