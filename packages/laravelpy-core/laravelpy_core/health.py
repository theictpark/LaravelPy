"""Health checks and monitoring for LaravelPy."""

from __future__ import annotations

import time
import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from threading import Lock
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class HealthStatus(Enum):
    """Health check status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    """Result of a health check."""
    name: str
    status: HealthStatus
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status.value,
            "message": self.message,
            "details": self.details,
            "duration_ms": round(self.duration_ms, 2),
            "timestamp": self.timestamp,
        }


class HealthCheck(ABC):
    """Abstract health check."""

    def __init__(self, name: str, timeout: float = 5.0):
        self.name = name
        self.timeout = timeout

    @abstractmethod
    def check(self) -> HealthCheckResult:
        """Perform the health check."""
        pass

    def run(self) -> HealthCheckResult:
        """Run the health check with timing."""
        start = time.time()
        try:
            result = self.check()
        except Exception as e:
            result = HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {e}",
            )
        result.duration_ms = (time.time() - start) * 1000
        return result


class DatabaseHealthCheck(HealthCheck):
    """Database connectivity health check."""

    def __init__(self, connection_factory: Callable, name: str = "database", timeout: float = 5.0):
        super().__init__(name, timeout)
        self.connection_factory = connection_factory

    def check(self) -> HealthCheckResult:
        try:
            conn = self.connection_factory()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            conn.close()

            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.HEALTHY,
                message="Database connection successful",
            )
        except Exception as e:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Database connection failed: {e}",
            )


class CacheHealthCheck(HealthCheck):
    """Cache connectivity health check."""

    def __init__(self, cache_manager: Any, name: str = "cache", timeout: float = 3.0):
        super().__init__(name, timeout)
        self.cache_manager = cache_manager

    def check(self) -> HealthCheckResult:
        try:
            test_key = "__health_check__"
            test_value = "ok"
            self.cache_manager.put(test_key, test_value, ttl=10)
            result = self.cache_manager.get(test_key)
            self.cache_manager.forget(test_key)

            if result == test_value:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.HEALTHY,
                    message="Cache connection successful",
                )
            else:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.DEGRADED,
                    message="Cache returned unexpected value",
                )
        except Exception as e:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Cache connection failed: {e}",
            )


class RedisHealthCheck(HealthCheck):
    """Redis connectivity health check."""

    def __init__(self, redis_client: Any, name: str = "redis", timeout: float = 3.0):
        super().__init__(name, timeout)
        self.redis_client = redis_client

    def check(self) -> HealthCheckResult:
        try:
            result = self.redis_client.ping()
            if result:
                info = self.redis_client.info("memory")
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.HEALTHY,
                    message="Redis connection successful",
                    details={"used_memory_human": info.get("used_memory_human", "unknown")},
                )
            else:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.UNHEALTHY,
                    message="Redis ping failed",
                )
        except Exception as e:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Redis connection failed: {e}",
            )


class DiskSpaceHealthCheck(HealthCheck):
    """Disk space health check."""

    def __init__(
        self,
        path: str = "/",
        warning_threshold: float = 0.8,
        critical_threshold: float = 0.95,
        name: str = "disk_space",
        timeout: float = 2.0,
    ):
        super().__init__(name, timeout)
        self.path = path
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold

    def check(self) -> HealthCheckResult:
        try:
            import shutil
            total, used, free = shutil.disk_usage(self.path)
            usage_percent = used / total

            if usage_percent >= self.critical_threshold:
                status = HealthStatus.UNHEALTHY
                message = f"Critical disk usage: {usage_percent:.1%}"
            elif usage_percent >= self.warning_threshold:
                status = HealthStatus.DEGRADED
                message = f"High disk usage: {usage_percent:.1%}"
            else:
                status = HealthStatus.HEALTHY
                message = f"Disk usage normal: {usage_percent:.1%}"

            return HealthCheckResult(
                name=self.name,
                status=status,
                message=message,
                details={
                    "total_gb": round(total / (1024**3), 2),
                    "used_gb": round(used / (1024**3), 2),
                    "free_gb": round(free / (1024**3), 2),
                    "usage_percent": round(usage_percent * 100, 1),
                },
            )
        except Exception as e:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNKNOWN,
                message=f"Disk check failed: {e}",
            )


class MemoryHealthCheck(HealthCheck):
    """Memory usage health check."""

    def __init__(
        self,
        warning_threshold: float = 0.8,
        critical_threshold: float = 0.95,
        name: str = "memory",
        timeout: float = 2.0,
    ):
        super().__init__(name, timeout)
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold

    def check(self) -> HealthCheckResult:
        try:
            import psutil
            process = psutil.Process()
            mem = process.memory_info()
            system_mem = psutil.virtual_memory()

            process_usage = mem.rss / system_mem.total

            if process_usage >= self.critical_threshold:
                status = HealthStatus.UNHEALTHY
                message = f"Critical memory usage: {process_usage:.1%}"
            elif process_usage >= self.warning_threshold:
                status = HealthStatus.DEGRADED
                message = f"High memory usage: {process_usage:.1%}"
            else:
                status = HealthStatus.HEALTHY
                message = f"Memory usage normal: {process_usage:.1%}"

            return HealthCheckResult(
                name=self.name,
                status=status,
                message=message,
                details={
                    "process_rss_mb": round(mem.rss / (1024**2), 2),
                    "process_vms_mb": round(mem.vms / (1024**2), 2),
                    "system_total_gb": round(system_mem.total / (1024**3), 2),
                    "system_available_gb": round(system_mem.available / (1024**3), 2),
                    "system_usage_percent": round(system_mem.percent, 1),
                    "process_usage_percent": round(process_usage * 100, 1),
                },
            )
        except ImportError:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNKNOWN,
                message="psutil not available",
            )
        except Exception as e:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNKNOWN,
                message=f"Memory check failed: {e}",
            )


class CustomHealthCheck(HealthCheck):
    """Custom health check with user-provided function."""

    def __init__(
        self,
        name: str,
        check_fn: Callable[[], bool],
        message: str = "",
        timeout: float = 5.0,
    ):
        super().__init__(name, timeout)
        self.check_fn = check_fn
        self.custom_message = message

    def check(self) -> HealthCheckResult:
        try:
            result = self.check_fn()
            if result:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.HEALTHY,
                    message=self.custom_message or "Custom check passed",
                )
            else:
                return HealthCheckResult(
                    name=self.name,
                    status=HealthStatus.UNHEALTHY,
                    message=self.custom_message or "Custom check failed",
                )
        except Exception as e:
            return HealthCheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Custom check error: {e}",
            )


class HealthCheckRegistry:
    """Registry for managing health checks."""

    def __init__(self):
        self._checks: Dict[str, HealthCheck] = {}
        self._lock = Lock()

    def register(self, check: HealthCheck) -> "HealthCheckRegistry":
        """Register a health check."""
        with self._lock:
            self._checks[check.name] = check
        return self

    def unregister(self, name: str) -> "HealthCheckRegistry":
        """Unregister a health check."""
        with self._lock:
            self._checks.pop(name, None)
        return self

    def get_check(self, name: str) -> Optional[HealthCheck]:
        """Get a health check by name."""
        with self._lock:
            return self._checks.get(name)

    def run_all(self, names: Optional[List[str]] = None) -> Dict[str, HealthCheckResult]:
        """Run all health checks."""
        with self._lock:
            checks_to_run = (
                {name: self._checks[name] for name in names if name in self._checks}
                if names
                else dict(self._checks)
            )

        results = {}
        for name, check in checks_to_run.items():
            results[name] = check.run()
        return results

    def get_overall_status(self, results: Optional[Dict[str, HealthCheckResult]] = None) -> HealthStatus:
        """Get overall health status from results."""
        if results is None:
            results = self.run_all()

        if not results:
            return HealthStatus.UNKNOWN

        statuses = [r.status for r in results.values()]

        if HealthStatus.UNHEALTHY in statuses:
            return HealthStatus.UNHEALTHY
        if HealthStatus.DEGRADED in statuses:
            return HealthStatus.DEGRADED
        if HealthStatus.HEALTHY in statuses:
            return HealthStatus.HEALTHY
        return HealthStatus.UNKNOWN


class HealthEndpoint:
    """HTTP endpoint for health checks."""

    def __init__(self, registry: HealthCheckRegistry):
        self.registry = registry

    def liveness(self) -> Dict[str, Any]:
        """Liveness probe - basic check that service is running."""
        return {
            "status": "alive",
            "timestamp": time.time(),
        }

    def readiness(self) -> Dict[str, Any]:
        """Readiness probe - check if service can handle requests."""
        results = self.registry.run_all()
        overall = self.registry.get_overall_status(results)

        return {
            "status": overall.value,
            "timestamp": time.time(),
            "checks": {name: result.to_dict() for name, result in results.items()},
        }

    def health(self) -> Dict[str, Any]:
        """Full health check endpoint."""
        results = self.registry.run_all()
        overall = self.registry.get_overall_status(results)

        return {
            "status": overall.value,
            "timestamp": time.time(),
            "checks": {name: result.to_dict() for name, result in results.items()},
        }


# Global health check registry
_health_registry = HealthCheckRegistry()


def get_health_registry() -> HealthCheckRegistry:
    """Get global health check registry."""
    return _health_registry


def register_health_check(check: HealthCheck) -> None:
    """Register a health check globally."""
    _health_registry.register(check)


def create_health_endpoint() -> HealthEndpoint:
    """Create health endpoint with global registry."""
    return HealthEndpoint(_health_registry)


# Convenience functions for common checks
def add_database_check(connection_factory: Callable, name: str = "database") -> None:
    """Add database health check."""
    _health_registry.register(DatabaseHealthCheck(connection_factory, name))


def add_cache_check(cache_manager: Any, name: str = "cache") -> None:
    """Add cache health check."""
    _health_registry.register(CacheHealthCheck(cache_manager, name))


def add_redis_check(redis_client: Any, name: str = "redis") -> None:
    """Add Redis health check."""
    _health_registry.register(RedisHealthCheck(redis_client, name))


def add_disk_check(path: str = "/", name: str = "disk_space") -> None:
    """Add disk space health check."""
    _health_registry.register(DiskSpaceHealthCheck(path, name=name))


def add_memory_check(name: str = "memory") -> None:
    """Add memory health check."""
    _health_registry.register(MemoryHealthCheck(name=name))


def add_custom_check(name: str, check_fn: Callable[[], bool], message: str = "") -> None:
    """Add custom health check."""
    _health_registry.register(CustomHealthCheck(name, check_fn, message))


__all__ = [
    "HealthStatus",
    "HealthCheckResult",
    "HealthCheck",
    "DatabaseHealthCheck",
    "CacheHealthCheck",
    "RedisHealthCheck",
    "DiskSpaceHealthCheck",
    "MemoryHealthCheck",
    "CustomHealthCheck",
    "HealthCheckRegistry",
    "HealthEndpoint",
    "get_health_registry",
    "register_health_check",
    "create_health_endpoint",
    "add_database_check",
    "add_cache_check",
    "add_redis_check",
    "add_disk_check",
    "add_memory_check",
    "add_custom_check",
]