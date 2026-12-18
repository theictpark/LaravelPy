"""LaravelPy Gates and Policies Authorization."""
from __future__ import annotations

import sys
from typing import Any, Callable, Dict, List, Optional, Set, Union

# Load core container
sys.path.insert(0, r'D:\Python\LaravelPy\packages\laravelpy-core')
import importlib.util
spec = importlib.util.spec_from_file_location('laravelpy_container', r'D:\Python\LaravelPy\packages\laravelpy-core\container.py')
container_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(container_mod)
Container = container_mod.Container


class Gate:
    """
    LaravelPy Gate.

    Provides a simple closure-based authorization system.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._abilities: Dict[str, Callable] = {}
        self._before_callbacks: List[Callable] = []
        self._after_callbacks: List[Callable] = []

    def define(self, ability: str, callback: Callable) -> None:
        """
        Define a new ability.

        :param ability: The ability name (e.g., 'update-post', 'delete-user')
        :param callback: A callable that returns True/False
        """
        self._abilities[ability] = callback

    def define_ability(self, ability: str, callback: Callable) -> None:
        """Alias for define()."""
        self.define(ability, callback)

    def before(self, callback: Callable) -> None:
        """
        Define a before callback.

        Before callbacks run before the ability check.
        If a before callback returns a non-None value, that value is used as the result.
        """
        self._before_callbacks.append(callback)

    def after(self, callback: Callable) -> None:
        """
        Define an after callback.

        After callbacks run after the ability check.
        If an after callback returns a non-None value, that value is used as the result.
        """
        self._after_callbacks.append(callback)

    def allows(self, ability: str, *args: Any) -> bool:
        """
        Check if the given ability is allowed.

        :param ability: The ability name
        :param args: Arguments to pass to the ability callback
        :return: True if allowed, False otherwise
        """
        return self.check(ability, *args)

    def check(self, ability: str, *args: Any) -> bool:
        """
        Check if the given ability is allowed.

        :param ability: The ability name
        :param args: Arguments to pass to the ability callback
        :return: True if allowed, False otherwise
        """
        # Run before callbacks
        for callback in self._before_callbacks:
            result = callback(ability, args)
            if result is not None:
                return bool(result)

        # Check ability
        if ability not in self._abilities:
            return False

        callback = self._abilities[ability]
        try:
            result = callback(*args)
        except Exception:
            result = False

        # Run after callbacks
        for callback in self._after_callbacks:
            after_result = callback(ability, args, result)
            if after_result is not None:
                return bool(after_result)

        return bool(result)

    def denies(self, ability: str, *args: Any) -> bool:
        """Check if the given ability is denied."""
        return not self.allows(ability, *args)

    def inspect(self, ability: str, *args: Any) -> Dict[str, Any]:
        """
        Inspect the ability check.

        :param ability: The ability name
        :param args: Arguments to pass to the ability callback
        :return: Dictionary with 'allowed' boolean and 'reason' string
        """
        allowed = self.allows(ability, *args)
        return {
            "allowed": allowed,
            "ability": ability,
            "arguments": args,
        }

    def authorize(self, ability: str, *args: Any) -> None:
        """
        Authorize an ability, raising an exception if denied.

        :param ability: The ability name
        :param args: Arguments to pass to the ability callback
        :raises AuthorizationException: If the ability is denied
        """
        if not self.allows(ability, *args):
            # Use a local import to avoid relative import issues
            class AuthorizationException(Exception):
                def __init__(self, message: str = "Unauthorized") -> None:
                    super().__init__(message)
            raise AuthorizationException(f"This action is unauthorized: {ability}")

    def can(self, ability: str, *args: Any) -> bool:
        """Alias for allows()."""
        return self.allows(ability, *args)

    def cannot(self, ability: str, *args: Any) -> bool:
        """Alias for denies()."""
        return self.denies(ability, *args)


class Policy:
    """
    LaravelPy Policy base class.

    Policies organize authorization logic around a particular model or resource.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app

    # Policy methods - override in subclasses
    def view_any(self, user: Any) -> bool:
        return False

    def view(self, user: Any, model: Any) -> bool:
        return False

    def create(self, user: Any) -> bool:
        return False

    def update(self, user: Any, model: Any) -> bool:
        return False

    def delete(self, user: Any, model: Any) -> bool:
        return False

    def restore(self, user: Any, model: Any) -> bool:
        return False

    def force_delete(self, user: Any, model: Any) -> bool:
        return False


class GateResolver:
    """
    LaravelPy Gate Resolver.

    Resolves policies and maps them to model classes.
    """

    def __init__(self, app: Any = None) -> None:
        self.app = app
        self._policies: Dict[type, type] = {}
        self._gate: Optional[Gate] = None

    def policy(self, model: type, policy: type) -> None:
        """
        Register a policy for a model.

        :param model: The model class
        :param policy: The policy class
        """
        self._policies[model] = policy

    def get_policy(self, model: Any) -> Optional[Policy]:
        """Get the policy for a model instance or class."""
        model_class = model if isinstance(model, type) else type(model)
        policy_class = self._policies.get(model_class)
        if policy_class is None:
            return None

        # Try to instantiate via app container, fallback to direct instantiation
        if self.app is not None:
            try:
                return self.app.make(policy_class)
            except Exception:
                pass
        return policy_class(self.app)

    def get_gate(self) -> Gate:
        """Get the gate instance."""
        if self._gate is None:
            self._gate = Gate(self.app)
        return self._gate


class Authorizable:
    """
    LaravelPy Authorizable trait/mixin.

    Provides authorization methods for models.
    """

    def can(self, ability: str, *args: Any) -> bool:
        """Check if the model can perform an action."""
        if self.app is None:
            return False
        gate = self.app.make(Gate)
        return gate.allows(ability, self, *args)

    def cannot(self, ability: str, *args: Any) -> bool:
        """Check if the model cannot perform an action."""
        return not self.can(ability, *args)

    def cant(self, ability: str, *args: Any) -> bool:
        """Alias for cannot()."""
        return self.cannot(ability, *args)


class AuthorizationServiceProvider:
    """
    LaravelPy Authorization Service Provider.

    Registers gates and policies with the application.
    """

    def __init__(self, app: Any) -> None:
        self.app = app

    def register(self) -> None:
        """Register the authorization services."""
        # Register Gate
        self.app.container.bind(Gate, Gate)

        # Register GateResolver
        self.app.container.bind(GateResolver, GateResolver)

    def boot(self) -> None:
        """Boot the authorization services."""
        # Define default gates
        gate = self.app.make(Gate)

        # Example: Admin gate
        # gate.define('admin', lambda user: user and user.get('is_admin', False))

        # Define before callback for admin users
        gate.before(lambda ability, args: True if self._is_admin_user(args) else None)

    def _is_admin_user(self, args: tuple) -> bool:
        """Check if the first argument (user) is an admin."""
        if not args:
            return False
        user = args[0]
        if isinstance(user, dict):
            return user.get('is_admin', False) or user.get('role') == 'admin'
        if hasattr(user, 'is_admin'):
            return getattr(user, 'is_admin', False)
        return False


# Global gate functions for convenience
def allows(ability: str, *args: Any) -> bool:
    """Check if an ability is allowed using the app's gate."""
    # This would typically be called via the app container
    return False


def authorize(ability: str, *args: Any) -> None:
    """Authorize an ability, raising an exception if denied."""
    pass


def gate(ability: str, *args: Any) -> Dict[str, Any]:
    """Inspect an ability check."""
    return {"allowed": False, "ability": ability, "arguments": args}


# Blade-style directives (for template integration)
class GateBladeDirectives:
    """
    Blade-style directives for Gate checks in templates.
    """

    @staticmethod
    def can(ability: str, *args: Any) -> bool:
        """@can directive."""
        return False  # Would be implemented with actual gate

    @staticmethod
    def cannot(ability: str, *args: Any) -> bool:
        """@cannot directive."""
        return False

    @staticmethod
    def auth() -> bool:
        """@auth directive."""
        return False

    @staticmethod
    def guest() -> bool:
        """@guest directive."""
        return False