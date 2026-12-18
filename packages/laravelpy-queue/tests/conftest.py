"""Pytest configuration for laravelpy-queue tests."""

import pytest
import sys
from pathlib import Path

# Add package root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(autouse=True)
def reset_global_state():
    """Reset global state before each test."""
    from laravelpy_queue.manager import set_queue_manager
    from laravelpy_queue.worker import get_queue_monitor

    # Reset global queue manager
    set_queue_manager(None)

    # Reset global monitor
    import laravelpy_queue.worker as worker_module
    worker_module._global_monitor = None

    yield

    # Cleanup after test
    set_queue_manager(None)
    worker_module._global_monitor = None