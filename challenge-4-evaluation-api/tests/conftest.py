"""Shared pytest configuration."""

import pytest


def pytest_configure(config: pytest.Config) -> None:
    """Register the marker for tests that call a live model."""
    config.addinivalue_line(
        "markers", "integration: calls a live model on Vertex AI; deselect with -m 'not integration'"
    )
