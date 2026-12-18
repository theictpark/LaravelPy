"""Graceful shutdown and worker lifecycle management for LaravelPy."""

from __future__ import annotations

import signal
import sys
import threading
import time
import logging
from typing import Callable, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class ShutdownSignal(Enum):
    """Supported shutdown signals."""
    SIGTERM = signal.SIGTERM
    SIGINT = signal.SIGINT


@dataclass
class LifecycleHook:
    """A lifecycle hook with priority."""
    callback: Callable
    priority: int = 0
    name: str = ""

    def __lt__(self, other: "LifecycleHook") -> bool:
        return self.priority < other.priority


class ApplicationLifecycle:
    """Manages application lifecycle with graceful shutdown support."""

    def __init__(self):
        self._startup_hooks: List[LifecycleHook] = []
        self._shutdown_hooks: List[LifecycleHook] = []
        self._shutdown_event = threading.Event()
        self._is_shutting_down = False
        self._is_running = False
        self._signal_handlers_installed = False

    def on_startup(self, callback: Callable, priority: int = 0, name: str = "") -> "ApplicationLifecycle":
        """Register a startup hook."""
        hook = LifecycleHook(callback=callback, priority=priority, name=name or callback.__name__)
        self._startup_hooks.append(hook)
        self._startup_hooks.sort()
        return self

    def on_shutdown(self, callback: Callable, priority: int = 0, name: str = "") -> "ApplicationLifecycle":
        """Register a shutdown hook."""
        hook = LifecycleHook(callback=callback, priority=priority, name=name or callback.__name__)
        self._shutdown_hooks.append(hook)
        self._shutdown_hooks.sort()
        return self

    def install_signal_handlers(self) -> None:
        """Install signal handlers for graceful shutdown."""
        if self._signal_handlers_installed:
            return

        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            self.shutdown()

        for sig in ShutdownSignal:
            try:
                signal.signal(sig.value, signal_handler)
            except (OSError, ValueError) as e:
                logger.warning(f"Could not install handler for {sig.name}: {e}")

        self._signal_handlers_installed = True

    def run_startup_hooks(self) -> None:
        """Execute all startup hooks in priority order."""
        logger.info("Running startup hooks...")
        for hook in self._startup_hooks:
            try:
                logger.debug(f"Running startup hook: {hook.name}")
                hook.callback()
            except Exception as e:
                logger.error(f"Startup hook '{hook.name}' failed: {e}")
                raise

    def shutdown(self, timeout: float = 30.0) -> None:
        """Initiate graceful shutdown."""
        if self._is_shutting_down:
            logger.warning("Shutdown already in progress")
            return

        self._is_shutting_down = True
        logger.info("Starting graceful shutdown...")

        # Run shutdown hooks in reverse priority order (highest priority first)
        for hook in reversed(self._shutdown_hooks):
            try:
                logger.debug(f"Running shutdown hook: {hook.name}")
                hook.callback()
            except Exception as e:
                logger.error(f"Shutdown hook '{hook.name}' failed: {e}")

        self._shutdown_event.set()
        logger.info("Graceful shutdown complete")

    def wait_for_shutdown(self, timeout: Optional[float] = None) -> bool:
        """Wait for shutdown signal."""
        return self._shutdown_event.wait(timeout)

    @property
    def is_shutting_down(self) -> bool:
        return self._is_shutting_down

    @property
    def is_running(self) -> bool:
        return self._is_running and not self._is_shutting_down

    def mark_running(self) -> None:
        self._is_running = True

    @contextmanager
    def lifespan(self):
        """Context manager for application lifespan."""
        try:
            self.install_signal_handlers()
            self.run_startup_hooks()
            self.mark_running()
            yield self
        finally:
            self.shutdown()


class WorkerLifecycle:
    """Manages worker process lifecycle."""

    def __init__(self, worker_id: str = ""):
        self.worker_id = worker_id or f"worker-{threading.current_thread().ident}"
        self._should_stop = threading.Event()
        self._is_processing = False
        self._current_job = None
        self._jobs_processed = 0
        self._start_time = time.time()
        self._lock = threading.Lock()

    def should_stop(self) -> bool:
        return self._should_stop.is_set()

    def stop(self, wait: bool = True, timeout: float = 30.0) -> None:
        """Signal worker to stop."""
        logger.info(f"Worker {self.worker_id} stopping...")
        self._should_stop.set()

        if wait:
            self.wait_until_idle(timeout)

    def wait_until_idle(self, timeout: float = 30.0) -> bool:
        """Wait until worker is not processing a job."""
        start = time.time()
        while self._is_processing:
            if time.time() - start > timeout:
                logger.warning(f"Worker {self.worker_id} did not become idle within {timeout}s")
                return False
            time.sleep(0.1)
        return True

    def mark_processing(self, job: any = None) -> None:
        """Mark worker as processing a job."""
        with self._lock:
            self._is_processing = True
            self._current_job = job

    def mark_idle(self) -> None:
        """Mark worker as idle."""
        with self._lock:
            self._is_processing = False
            self._current_job = None
            self._jobs_processed += 1

    @property
    def jobs_processed(self) -> int:
        return self._jobs_processed

    @property
    def uptime(self) -> float:
        return time.time() - self._start_time

    @property
    def is_processing(self) -> bool:
        with self._lock:
            return self._is_processing

    def get_status(self) -> dict:
        with self._lock:
            return {
                "worker_id": self.worker_id,
                "status": "processing" if self._is_processing else "idle",
                "current_job": str(self._current_job) if self._current_job else None,
                "jobs_processed": self._jobs_processed,
                "uptime": self.uptime,
            }


class WorkerManager:
    """Manages multiple workers with lifecycle control."""

    def __init__(self, num_workers: int = 4):
        self.num_workers = num_workers
        self._workers: List[WorkerLifecycle] = []
        self._stop_event = threading.Event()

    def start_workers(self, worker_factory: Callable[[int], WorkerLifecycle]) -> List[threading.Thread]:
        """Start worker threads."""
        threads = []
        for i in range(self.num_workers):
            worker = worker_factory(i)
            self._workers.append(worker)
            thread = threading.Thread(target=self._run_worker, args=(worker,), daemon=True)
            thread.start()
            threads.append(thread)
        return threads

    def _run_worker(self, worker: WorkerLifecycle) -> None:
        """Run worker loop."""
        try:
            while not worker.should_stop():
                # Worker implementation would go here
                # This is a base class - actual work done by subclasses
                time.sleep(1)
        except Exception as e:
            logger.error(f"Worker {worker.worker_id} crashed: {e}")

    def stop_all(self, timeout: float = 30.0) -> None:
        """Stop all workers gracefully."""
        logger.info(f"Stopping {len(self._workers)} workers...")
        self._stop_event.set()

        for worker in self._workers:
            worker.stop(wait=True, timeout=timeout / max(len(self._workers), 1))

        logger.info("All workers stopped")

    def get_status(self) -> List[dict]:
        """Get status of all workers."""
        return [w.get_status() for w in self._workers]

    @property
    def total_jobs_processed(self) -> int:
        return sum(w.jobs_processed for w in self._workers)


# Global lifecycle instance
_lifecycle = ApplicationLifecycle()


def get_lifecycle() -> ApplicationLifecycle:
    """Get global lifecycle instance."""
    return _lifecycle


def on_startup(callback: Callable, priority: int = 0, name: str = "") -> None:
    """Register a startup hook."""
    _lifecycle.on_startup(callback, priority, name)


def on_shutdown(callback: Callable, priority: int = 0, name: str = "") -> None:
    """Register a shutdown hook."""
    _lifecycle.on_shutdown(callback, priority, name)


@contextmanager
def application_lifespan():
    """Context manager for application lifespan."""
    with _lifecycle.lifespan() as lifecycle:
        yield lifecycle


__all__ = [
    "ApplicationLifecycle",
    "WorkerLifecycle",
    "WorkerManager",
    "LifecycleHook",
    "ShutdownSignal",
    "get_lifecycle",
    "on_startup",
    "on_shutdown",
    "application_lifespan",
]