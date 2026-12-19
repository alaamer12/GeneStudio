"""Platform component tests - migrated from scripts/test_sequence_management.py.

Converts the old print-based manual script into real pytest assertions
covering cache, resource monitoring, search engine, pagination, and the
sequence-management ViewModel.
"""

import pytest


def test_cache_manager_roundtrip():
    from genestudio.platform.cache_manager import get_cache_manager

    cache = get_cache_manager()
    cache.put("test_key", {"data": "test_value"})
    result = cache.get("test_key")
    assert result["data"] == "test_value"
    stats = cache.get_stats()
    assert "memory_cache" in stats


def test_resource_monitor_snapshot():
    from genestudio.platform.resource_manager import (
        get_memory_manager,
        get_resource_monitor,
    )

    monitor = get_resource_monitor()
    snapshot = monitor.get_current_snapshot()
    assert snapshot.memory_mb > 0

    memory_mgr = get_memory_manager()
    memory_info = memory_mgr.get_memory_info()
    assert "rss_mb" in memory_info


def test_search_engine_index_and_search():
    from genestudio.services.search_engine import get_search_engine

    search = get_search_engine()
    test_data = [
        {"id": 1, "title": "Test Sequence 1", "content": "ATCGATCG"},
        {"id": 2, "title": "Test Sequence 2", "content": "GCTAGCTA"},
    ]
    search.build_index("test_sequences", test_data)
    results = search.search("Test", data_types=["test_sequences"])
    assert isinstance(results, list)
    suggestions = search.suggest("Test")
    assert isinstance(suggestions, list)


def test_virtual_scroll_manager_range():
    from genestudio.platform.pagination import VirtualScrollManager

    mgr = VirtualScrollManager(total_items=1000, visible_items=20)
    start, end = mgr.get_visible_range()
    assert 0 <= start < end <= 1000
    assert mgr.get_total_height() == 1000 * mgr.item_height

    # Scrolling far down moves the visible window forward
    mgr.update_scroll_position(500 * mgr.item_height)
    start2, _ = mgr.get_visible_range()
    assert start2 > start


def test_chunked_processor():
    from genestudio.platform.pagination import ChunkedProcessor

    processor = ChunkedProcessor(chunk_size=10)
    assert processor.chunk_size == 10


def test_sequence_management_viewmodel_basics():
    from genestudio.ui.viewmodels.sequence_management_viewmodel import (
        SequenceManagementViewModel,
    )

    vm = SequenceManagementViewModel()
    try:
        assert isinstance(vm.get_all_state(), dict)
        vm.update_state("test_key", "test_value")
        assert vm.get_state("test_key") == "test_value"

        vm.set_page_size(25)
        assert vm.get_state("page_size") == 25
        vm.set_page(0)
        assert vm.get_state("current_page") == 0
    finally:
        vm.cleanup()
