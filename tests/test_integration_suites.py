"""Pytest lane for the ported integration harness (tests/integration_tester.py).

Each built-in suite runs against an isolated DuckDB in tmp_path so the harness
never touches the real application database.
"""

from __future__ import annotations

import pytest

from genestudio.persistence.db_manager import DatabaseManager
from genestudio.services.session import reset_session
from integration_tester import IntegrationTester

SUITE_NAMES = [
    "Database Integration",
    "Service Layer",
    "File Operations",
    "Resource Management",
    "Error Handling",
    "End-to-End Workflows",
]


@pytest.fixture()
def tester(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "genestudio.platform.platform_dirs.get_database_dir", lambda: tmp_path
    )
    monkeypatch.chdir(tmp_path)  # harness writes ./test_data
    DatabaseManager._instance = None
    reset_session()
    yield IntegrationTester()
    DatabaseManager._instance = None
    reset_session()


@pytest.mark.parametrize("suite_name", SUITE_NAMES)
def test_integration_suite(tester, suite_name):
    result = tester.run_suite(suite_name)
    failures = [
        r for r in result["results"]
        if r["status"] in ("failed", "error")
    ]
    assert not failures, (
        f"{suite_name}: {len(failures)} failing tests -> "
        + "; ".join(f"{f['test_name']}: {f.get('message') or f.get('error')}" for f in failures)
    )
    assert result["total"] > 0
