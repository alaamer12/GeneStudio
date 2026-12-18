"""Shared pytest fixtures for GeneStudio.

Lane markers (see pyproject [tool.pytest.ini_options]):
- default: unit + property tests, no display required
- ``gui``: requires a real display (CustomTkinter / matplotlib TkAgg)
"""

from __future__ import annotations

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "gui: tests requiring a display (CustomTkinter/matplotlib TkAgg)",
    )
