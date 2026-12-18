"""Tests for lifecycle management."""

import time
import threading
from laravelpy_core.lifecycle import (
    ApplicationLifecycle,
    WorkerLifecycle,
    WorkerManager,
    LifecycleHook,
    get_lifecycle,
    on_startup,
    on_shutdown,
    application_lifespan,
)


def test_lifecycle_hooks():
    """Test lifecycle hook registration and execution."""
    lifecycle = ApplicationLifecycle()
    executed = []

    def startup_hook():
        executed.append("startup")

    def shutdown_hook():
        executed.append("shutdown")

    lifecycle.on_startup(startup_hook)
    lifecycle.on_shutdown(shutdown_hook)

    lifecycle.run_startup_hooks()
    assert "startup" in executed

    lifecycle.shutdown()
    assert "shutdown" in executed


def test_lifecycle_priority():
    """Test hook priority ordering."""
    lifecycle = ApplicationLifecycle()
    executed = []

    lifecycle.on_startup(lambda: executed.append(3), priority=3)
    lifecycle.on_startup(lambda: executed.append(1), priority=1)
    lifecycle.on_startup(lambda: executed.append(2), priority=2)

    lifecycle.run_startup_hooks()
    assert executed == [1, 2, 3]


def test_shutdown_reverse_priority():
    """Test shutdown hooks run in reverse priority."""
    lifecycle = ApplicationLifecycle()
    executed = []

    lifecycle.on_shutdown(lambda: executed.append(1), priority=1)
    lifecycle.on_shutdown(lambda: executed.append(3), priority=3)
    lifecycle.on_shutdown(lambda: executed.append(2), priority=2)

    lifecycle.shutdown()
    # Shutdown runs in reverse priority order
    assert executed == [3, 2, 1]


def test_signal_handlers():
    """Test signal handler installation."""
    lifecycle = ApplicationLifecycle()
    lifecycle.install_signal_handlers()
    assert lifecycle._signal_handlers_installed


def test_wait_for_shutdown():
    """Test waiting for shutdown."""
    lifecycle = ApplicationLifecycle()

    def trigger_shutdown():
        time.sleep(0.1)
        lifecycle.shutdown()

    thread = threading.Thread(target=trigger_shutdown)
    thread.start()

    result = lifecycle.wait_for_shutdown(timeout=1.0)
    assert result is True
    thread.join()


def test_worker_lifecycle():
    """Test worker lifecycle."""
    worker = WorkerLifecycle("test-worker")

    assert not worker.should_stop()
    assert worker.jobs_processed == 0
    assert worker.uptime >= 0

    worker.stop(wait=False)
    assert worker.should_stop()


def test_worker_processing():
    """Test worker job processing tracking."""
    worker = WorkerLifecycle("test-worker")

    worker.mark_processing("job-1")
    assert worker.is_processing
    assert worker._current_job == "job-1"

    worker.mark_idle()
    assert not worker.is_processing
    assert worker.jobs_processed == 1


def test_worker_status():
    """Test worker status reporting."""
    worker = WorkerLifecycle("test-worker")
    worker.mark_processing("job-1")

    status = worker.get_status()
    assert status["worker_id"] == "test-worker"
    assert status["status"] == "processing"
    assert status["current_job"] == "job-1"
    assert status["jobs_processed"] == 0


def test_worker_manager():
    """Test worker manager."""
    manager = WorkerManager(num_workers=2)

    def worker_factory(i):
        return WorkerLifecycle(f"worker-{i}")

    threads = manager.start_workers(worker_factory)
    assert len(threads) == 2
    assert len(manager._workers) == 2

    # Check status
    statuses = manager.get_status()
    assert len(statuses) == 2

    manager.stop_all(timeout=1.0)


def test_global_lifecycle():
    """Test global lifecycle functions."""
    # Reset global lifecycle
    import laravelpy_core.lifecycle as lifecycle_module
    lifecycle_module._lifecycle = ApplicationLifecycle()

    executed = []

    @on_startup
    def startup():
        executed.append("startup")

    @on_shutdown
    def shutdown():
        executed.append("shutdown")

    lifecycle = get_lifecycle()
    lifecycle.run_startup_hooks()
    assert "startup" in executed

    lifecycle.shutdown()
    assert "shutdown" in executed


def test_lifespan_context():
    """Test application lifespan context manager."""
    import laravelpy_core.lifecycle as lifecycle_module
    lifecycle_module._lifecycle = ApplicationLifecycle()

    executed = []

    @on_startup
    def startup():
        executed.append("startup")

    @on_shutdown
    def shutdown():
        executed.append("shutdown")

    with application_lifespan() as lifecycle:
        assert lifecycle.is_running
        assert "startup" in executed

    assert "shutdown" in executed


if __name__ == "__main__":
    test_lifecycle_hooks()
    test_lifecycle_priority()
    test_shutdown_reverse_priority()
    test_signal_handlers()
    test_wait_for_shutdown()
    test_worker_lifecycle()
    test_worker_processing()
    test_worker_status()
    test_worker_manager()
    test_global_lifecycle()
    test_lifespan_context()
    print("All lifecycle tests passed!")