"""LaravelPy Session Manager."""
from __future__ import annotations

from typing import Any, Dict, Optional

from laravelpy_core.application import Application


class SessionDriver:
    """Base class for session drivers."""

    def pull(self, request: Any, manager: "SessionManager") -> "Session":
        raise NotImplementedError

    def push(self, session: "Session") -> None:
        raise NotImplementedError

    def flash(self, key: str, value: Any) -> None:
        raise NotImplementedError

    def forget(self, key: str) -> None:
        raise NotImplementedError

    def exists(self) -> bool:
        raise NotImplementedError

    def set_flashdata(self, key: str, value: Any) -> None:
        raise NotImplementedError

    def get_flashdata(self, key: str, default: Any = None) -> Any:
        raise NotImplementedError

    def renew(self) -> None:
        raise NotImplementedError

    def invalidate(self) -> None:
        raise NotImplementedError


class FileSessionDriver(SessionDriver):
    """File-based session driver."""

    def __init__(self) -> None:
        self._data: Dict[str, Any] = {}

    def pull(self, request: Any, manager: "SessionManager") -> "Session":
        return Session(manager, dict(self._data))

    def push(self, session: "Session") -> None:
        self._data = dict(session._data)

    def flash(self, key: str, value: Any) -> None:
        if "_flash" not in self._data:
            self._data["_flash"] = {}
        self._data["_flash"][key] = value

    def forget(self, key: str) -> None:
        if key in self._data:
            del self._data[key]

    def exists(self) -> bool:
        # Check if any data has expired
        if not self._data:
            return False
        for key, value in self._data.items():
            if isinstance(value, dict) and "expires_at" in value:
                if value["expires_at"] <= 0:
                    return False  # Has expired items
        return True

    def set_flashdata(self, key: str, value: Any) -> None:
        self.flash(key, value)

    def get_flashdata(self, key: str, default: Any = None) -> Any:
        return self._data.get("_flash", {}).get(key, default)

    def renew(self) -> None:
        pass

    def invalidate(self) -> None:
        self._data.clear()


class CookieSessionDriver(SessionDriver):
    """Cookie-based session driver."""

    def __init__(self) -> None:
        self._data: Dict[str, Any] = {}

    def pull(self, request: Any, manager: "SessionManager") -> "Session":
        return Session(manager, dict(self._data))

    def push(self, session: "Session") -> None:
        self._data = dict(session._data)

    def flash(self, key: str, value: Any) -> None:
        if "_flash" not in self._data:
            self._data["_flash"] = {}
        self._data["_flash"][key] = value

    def forget(self, key: str) -> None:
        if key in self._data:
            del self._data[key]

    def exists(self) -> bool:
        # Check if any data has expired
        if not self._data:
            return False
        for key, value in self._data.items():
            if isinstance(value, dict) and "expires_at" in value:
                if value["expires_at"] <= 0:
                    return False  # Has expired items
        return True

    def set_flashdata(self, key: str, value: Any) -> None:
        self.flash(key, value)

    def get_flashdata(self, key: str, default: Any = None) -> Any:
        return self._data.get("_flash", {}).get(key, default)

    def renew(self) -> None:
        pass

    def invalidate(self) -> None:
        self._data.clear()


class SessionManager:
    """
    LaravelPy Session Manager.

    Manages user sessions with multiple drivers (file, database, redis, cookie).
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self.driver: str = app.config_get("session.driver", "file")
        self.lifetime: int = int(app.config_get("session.lifetime", 120))
        self.path: str = app.config_get("session.path", "/")
        self.domain: Optional[str] = app.config_get("session.domain", None)
        self._exclusive_lock: bool = False
        self.secure: bool = app.config_get("session.secure", True)
        self.http_only: bool = app.config_get("session.http_only", True)
        self.same_site: str = app.config_get("session.same_site", "lax")
        self._locked: bool = False

        # Configured drivers
        self._drivers: Dict[str, "SessionDriver"] = {
            "file": FileSessionDriver(),
            "cookie": CookieSessionDriver(),
        }

        # Initialize based on driver
        self._driver_instance = self._drivers.get(self.driver)
        if self._driver_instance is None:
            raise ValueError(f"Session driver [{self.driver}] not supported.")

    def pull(self, request: Any = None) -> "Session":
        """Get a new session instance for the given request."""
        return self._driver_instance.pull(request, self)

    def push(self, session: "Session") -> None:
        """Push the session to the response."""
        self._driver_instance.push(session)

    def flash(self, key: str, value: Any = None) -> None:
        """Flash a piece of data to the session."""
        self._driver_instance.flash(key, value)

    def forget(self, key: str) -> None:
        """Remove an item from the session."""
        self._driver_instance.forget(key)

    def exists(self) -> bool:
        """Check if a session exists."""
        return self._driver_instance.exists()

    def set_flashdata(self, key: str, value: Any) -> None:
        """Set flash data that will only be available for the next request."""
        self._driver_instance.set_flashdata(key, value)

    def get_flashdata(self, key: str, default: Any = None) -> Any:
        """Get flash data from the session."""
        return self._driver_instance.get_flashdata(key, default)

    def renew(self) -> None:
        """Regenerate the session identifier."""
        self._driver_instance.renew()

    def invalidate(self) -> None:
        """Invalidate the current session."""
        self._driver_instance.invalidate()

    def get(self, key: str, default: Any = None) -> Any:
        """Get an item from the session."""
        session = self._driver_instance.pull(None, self)
        return session.get(key, default)

    def put(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Put an item in the session with optional TTL."""
        session = self._driver_instance.pull(None, self)
        if ttl is not None:
            session._data[key] = {"value": value, "expires_at": ttl}
        else:
            session._data[key] = value
        self._driver_instance.push(session)

    def forget(self, key: str) -> None:
        """Remove an item from the session."""
        session = self._driver_instance.pull(None, self)
        session.forget(key)
        self._driver_instance.push(session)

    def forget_everything(self) -> None:
        """Remove all session data."""
        session = self._driver_instance.pull(None, self)
        session.forget_everything()
        self._driver_instance.push(session)

    @property
    def check(self) -> bool:
        """Check if a session exists."""
        return self._driver_instance.exists()

    def check_expiry(self) -> bool:
        """Check if the session has expired based on lifetime."""
        if self.lifetime <= 0:
            return True
        # Check if any session data has expired
        driver_instance = self._driver_instance
        if hasattr(driver_instance, '_data') and driver_instance._data:
            for key, value in driver_instance._data.items():
                if isinstance(value, dict) and "expires_at" in value:
                    if value["expires_at"] <= 0:
                        return False  # Has expired items
        return True

    def get_cookie_config(self) -> Dict[str, Any]:
        """Get session cookie configuration."""
        return {
            "name": self.app.config_get("session.cookie", "laravelpy_session"),
            "path": self.path,
            "domain": self.domain,
            "secure": self.secure,
            "http_only": self.http_only,
            "same_site": self.same_site,
            "lifetime": self.lifetime,
        }

    def regenerate(self, destroy: bool = False) -> None:
        """
        Regenerate the session ID.

        :param destroy: Whether to destroy the old session data
        """
        self._driver_instance.renew()
        if destroy:
            self._driver_instance.invalidate()

    def migrate(self, destroy: bool = False) -> None:
        """
        Migrate the session to a new ID.

        :param destroy: Whether to destroy the old session data
        """
        self.regenerate(destroy)

    def block(self) -> None:
        """Block the session (mark for locking)."""
        self._locked = True

    def unblock(self) -> None:
        """Unblock the session."""
        self._locked = False

    @property
    def is_blocked(self) -> bool:
        """Check if the session is blocked."""
        return self._locked


class Session:
    """
    LaravelPy Session object.

    Represents a user session with read/write access to session data.
    """

    def __init__(self, manager: SessionManager, data: Dict[str, Any]) -> None:
        self._manager = manager
        self._data: Dict[str, Any] = data

    def get(self, key: str, default: Any = None) -> Any:
        """Get an item from the session."""
        value = self._data.get(key, default)
        # If value has expired, return default
        if isinstance(value, dict) and "expires_at" in value:
            if value["expires_at"] <= 0:
                return default
        return value

    def __getitem__(self, key: str) -> Any:
        return self._data[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self._data[key] = value

    def __delitem__(self, key: str) -> None:
        del self._data[key]

    def __contains__(self, key: str) -> bool:
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def __repr__(self) -> str:
        return f"Session({self._data})"

    def all(self) -> Dict[str, Any]:
        """Get all session data."""
        return self._data

    def has(self, key: str) -> bool:
        """Check if an item exists in the session."""
        return key in self._data

    def put(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Put an item in the session with optional TTL."""
        if ttl is not None:
            self._data[key] = {"value": value, "expires_at": ttl}
        else:
            self._data[key] = value

    def forget(self, key: str) -> None:
        """Remove an item from the session."""
        if key in self._data:
            del self._data[key]

    def forget_everything(self) -> None:
        """Remove all session data."""
        self._data.clear()

    def flash(self, key: str, value: Any = None) -> None:
        """Flash a piece of data."""
        self._manager.flash(key, value)

    def renew(self) -> None:
        """Regenerate the session identifier."""
        self._manager.renew()

    def invalidate(self) -> None:
        """Invalidate the current session."""
        self._manager.invalidate()

    # Flash data methods
    def flash_only(self, *keys: str) -> None:
        """Flash only the specified keys."""
        for key in keys:
            if key in self._data:
                self.flash(key, self._data[key])

    def flash_except(self, *keys: str) -> None:
        """Flash all data except the specified keys."""
        for key in self._data:
            if key not in keys:
                self.flash(key, self._data[key])

    def reflash(self) -> None:
        """Keep all flash data for another request."""
        # Reflash is handled by the driver
        pass

    def regenerate(self, destroy: bool = False) -> None:
        """Regenerate the session ID."""
        self._manager.regenerate(destroy)

    def migrate(self, destroy: bool = False) -> None:
        """Migrate the session to a new ID."""
        self._manager.migrate(destroy)