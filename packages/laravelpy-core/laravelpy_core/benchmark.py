"""Performance benchmarking utilities for LaravelPy."""

from __future__ import annotations

import time
import statistics
import logging
from typing import Dict, Any, List, Callable, Optional
from dataclasses import dataclass, field
from contextlib import contextmanager
from functools import wraps
import threading

logger = logging.getLogger(__name__)


@dataclass
class BenchmarkResult:
    """Result of a benchmark run."""
    name: str
    iterations: int
    total_time: float
    min_time: float
    max_time: float
    mean_time: float
    median_time: float
    std_dev: float
    ops_per_second: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "iterations": self.iterations,
            "total_time": round(self.total_time, 4),
            "min_time": round(self.min_time * 1000, 2),
            "max_time": round(self.max_time * 1000, 2),
            "mean_time": round(self.mean_time * 1000, 2),
            "median_time": round(self.median_time * 1000, 2),
            "std_dev": round(self.std_dev * 1000, 2),
            "ops_per_second": round(self.ops_per_second, 2),
        }

    def __str__(self) -> str:
        return (
            f"{self.name}: {self.iterations} iterations, "
            f"mean={self.mean_time*1000:.2f}ms, "
            f"median={self.median_time*1000:.2f}ms, "
            f"ops/sec={self.ops_per_second:.2f}"
        )


class Benchmark:
    """Performance benchmark runner."""

    def __init__(self, name: str, warmup: int = 10):
        self.name = name
        self.warmup = warmup
        self._results: List[float] = []

    def run(self, func: Callable, iterations: int = 1000, *args, **kwargs) -> BenchmarkResult:
        """Run benchmark."""
        logger.info(f"Starting benchmark: {self.name} ({iterations} iterations)")

        # Warmup
        for _ in range(self.warmup):
            func(*args, **kwargs)

        # Benchmark
        self._results = []
        start_total = time.perf_counter()

        for _ in range(iterations):
            start = time.perf_counter()
            func(*args, **kwargs)
            end = time.perf_counter()
            self._results.append(end - start)

        total_time = time.perf_counter() - start_total

        # Calculate statistics
        min_time = min(self._results)
        max_time = max(self._results)
        mean_time = statistics.mean(self._results)
        median_time = statistics.median(self._results)
        std_dev = statistics.stdev(self._results) if len(self._results) > 1 else 0
        ops_per_second = iterations / total_time if total_time > 0 else 0

        result = BenchmarkResult(
            name=self.name,
            iterations=iterations,
            total_time=total_time,
            min_time=min_time,
            max_time=max_time,
            mean_time=mean_time,
            median_time=median_time,
            std_dev=std_dev,
            ops_per_second=ops_per_second,
        )

        logger.info(f"Benchmark complete: {result}")
        return result

    def run_async(self, func: Callable, iterations: int = 1000, *args, **kwargs) -> BenchmarkResult:
        """Run async benchmark."""
        import asyncio

        async def run_iteration():
            start = time.perf_counter()
            await func(*args, **kwargs)
            return time.perf_counter() - start

        async def run_benchmark():
            # Warmup
            for _ in range(self.warmup):
                await func(*args, **kwargs)

            # Benchmark
            results = []
            start_total = time.perf_counter()

            for _ in range(iterations):
                results.append(await run_iteration())

            total_time = time.perf_counter() - start_total
            return results, total_time

        results, total_time = asyncio.run(run_benchmark())

        min_time = min(results)
        max_time = max(results)
        mean_time = statistics.mean(results)
        median_time = statistics.median(results)
        std_dev = statistics.stdev(results) if len(results) > 1 else 0
        ops_per_second = iterations / total_time if total_time > 0 else 0

        return BenchmarkResult(
            name=self.name,
            iterations=iterations,
            total_time=total_time,
            min_time=min_time,
            max_time=max_time,
            mean_time=mean_time,
            median_time=median_time,
            std_dev=std_dev,
            ops_per_second=ops_per_second,
        )


class BenchmarkSuite:
    """Collection of benchmarks."""

    def __init__(self, name: str):
        self.name = name
        self._benchmarks: List[Benchmark] = []

    def add(self, benchmark: Benchmark) -> "BenchmarkSuite":
        self._benchmarks.append(benchmark)
        return self

    def run_all(self, iterations: int = 1000) -> Dict[str, BenchmarkResult]:
        """Run all benchmarks."""
        results = {}
        for benchmark in self._benchmarks:
            # This is a placeholder - actual functions would be passed
            pass
        return results

    def compare(self, other: "BenchmarkSuite") -> Dict[str, Any]:
        """Compare with another suite."""
        return {}


@dataclass
class ProfilerResult:
    """Result of profiling."""
    function_name: str
    call_count: int
    total_time: float
    avg_time: float
    cumulative_time: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "function": self.function_name,
            "calls": self.call_count,
            "total_time": round(self.total_time, 4),
            "avg_time": round(self.avg_time * 1000, 2),
            "cumulative_time": round(self.cumulative_time * 1000, 2),
        }


class Profiler:
    """Function profiler."""

    def __init__(self):
        self._stats: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def profile(self, func: Callable) -> Callable:
        """Decorator to profile a function."""
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                duration = time.perf_counter() - start
                self._record(func.__name__, duration)
        return wrapper

    def _record(self, name: str, duration: float) -> None:
        with self._lock:
            if name not in self._stats:
                self._stats[name] = {"count": 0, "total_time": 0.0}
            self._stats[name]["count"] += 1
            self._stats[name]["total_time"] += duration

    def get_results(self) -> List[ProfilerResult]:
        """Get profiling results."""
        results = []
        with self._lock:
            for name, stats in self._stats.items():
                results.append(ProfilerResult(
                    function_name=name,
                    call_count=stats["count"],
                    total_time=stats["total_time"],
                    avg_time=stats["total_time"] / stats["count"] if stats["count"] > 0 else 0,
                    cumulative_time=stats["total_time"],
                ))
        return sorted(results, key=lambda x: x.cumulative_time, reverse=True)

    def reset(self) -> None:
        """Reset profiler."""
        with self._lock:
            self._stats.clear()

    def print_results(self, top: int = 20) -> None:
        """Print profiling results."""
        results = self.get_results()
        print(f"\n{'Function':<40} {'Calls':>8} {'Total(ms)':>12} {'Avg(ms)':>10} {'Cumulative(ms)':>14}")
        print("-" * 90)
        for r in results[:top]:
            print(f"{r.function_name:<40} {r.call_count:>8} {r.total_time*1000:>12.2f} {r.avg_time*1000:>10.2f} {r.cumulative_time*1000:>14.2f}")


class PerformanceMonitor:
    """Monitor performance metrics over time."""

    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        self._metrics: Dict[str, List[float]] = {}
        self._lock = threading.Lock()

    def record(self, name: str, value: float) -> None:
        """Record a metric value."""
        with self._lock:
            if name not in self._metrics:
                self._metrics[name] = []
            self._metrics[name].append(value)
            # Trim window
            if len(self._metrics[name]) > self.window_size:
                self._metrics[name] = self._metrics[name][-self.window_size:]

    def get_stats(self, name: str) -> Optional[Dict[str, float]]:
        """Get statistics for a metric."""
        with self._lock:
            if name not in self._metrics or not self._metrics[name]:
                return None

            values = self._metrics[name]
            return {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": statistics.mean(values),
                "median": statistics.median(values),
                "std_dev": statistics.stdev(values) if len(values) > 1 else 0,
                "p50": self._percentile(values, 50),
                "p90": self._percentile(values, 90),
                "p95": self._percentile(values, 95),
                "p99": self._percentile(values, 99),
            }

    def _percentile(self, values: List[float], percentile: int) -> float:
        """Calculate percentile."""
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]

    def get_all_stats(self) -> Dict[str, Dict[str, float]]:
        """Get all metric statistics."""
        with self._lock:
            return {name: self.get_stats(name) for name in self._metrics}

    def reset(self) -> None:
        """Reset all metrics."""
        with self._lock:
            self._metrics.clear()


# Global profiler and monitor
_profiler = Profiler()
_monitor = PerformanceMonitor()


def get_profiler() -> Profiler:
    """Get global profiler."""
    return _profiler


def get_monitor() -> PerformanceMonitor:
    """Get global performance monitor."""
    return _monitor


def profile(func: Callable) -> Callable:
    """Decorator to profile a function."""
    return _profiler.profile(func)


def monitor(name: str) -> Callable:
    """Decorator to monitor function execution time."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                duration = time.perf_counter() - start
                _monitor.record(name, duration)
        return wrapper
    return decorator


@contextmanager
def measure(name: str):
    """Context manager to measure execution time."""
    start = time.perf_counter()
    try:
        yield
    finally:
        duration = time.perf_counter() - start
        _monitor.record(name, duration)


def benchmark(name: str, iterations: int = 1000, warmup: int = 10) -> Callable:
    """Decorator to benchmark a function."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            bench = Benchmark(name, warmup)
            return bench.run(func, iterations, *args, **kwargs)
        return wrapper
    return decorator


def run_benchmarks(
    benchmarks: Dict[str, Callable],
    iterations: int = 1000,
    warmup: int = 10,
) -> Dict[str, BenchmarkResult]:
    """Run multiple benchmarks."""
    results = {}
    for name, func in benchmarks.items():
        bench = Benchmark(name, warmup)
        results[name] = bench.run(func, iterations)
    return results


def print_benchmark_comparison(results: Dict[str, BenchmarkResult]) -> None:
    """Print benchmark comparison table."""
    print(f"\n{'Benchmark':<40} {'Iterations':>10} {'Mean(ms)':>10} {'Median(ms)':>12} {'Ops/sec':>12}")
    print("-" * 90)
    for name, result in sorted(results.items(), key=lambda x: x[1].mean_time):
        print(f"{name:<40} {result.iterations:>10} {result.mean_time*1000:>10.2f} {result.median_time*1000:>12.2f} {result.ops_per_second:>12.2f}")


__all__ = [
    "BenchmarkResult",
    "Benchmark",
    "BenchmarkSuite",
    "ProfilerResult",
    "Profiler",
    "PerformanceMonitor",
    "get_profiler",
    "get_monitor",
    "profile",
    "monitor",
    "measure",
    "benchmark",
    "run_benchmarks",
    "print_benchmark_comparison",
]