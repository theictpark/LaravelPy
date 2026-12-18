"""LaravelPy Service Container - Inversion of Control container."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Set, Type, TypeVar, Union

# Avoid relative imports when loaded standalone
LARAVELPY_CORE_PACKAGE = r"D:\Python\LaravelPy\packages\laravelpy-core"

class BindingScope:
    """Scope for bindings: singleton, simple, scoped."""
    SIMPLE = "simple"
    SINGLETON = "singleton"
    SCOPED = "scoped"


class Container:
    """
    LaravelPy Service Container.

    Manages class dependencies and performs dependency injection.
    Supports binding, resolution, contextual binding, tags, and more.
    """

    def __init__(self, app: Optional[Any] = None) -> None:
        self._app = app
        self._bindings: Dict[str, Binding] = {}
        self._instances: Dict[str, Any] = {}
        self._tags: Dict[str, Set[str]] = {}
        self._wrapped: Dict[str, Any] = {}
        self._resolving: Set[str] = set()  # For circular dependency detection

    def bind(self, abstraction: Type[T], concrete: Type[T] | None = None,
             scope: str = BindingScope.SIMPLE) -> Binding:
        """
        Bind an abstraction to a concrete class.

        :param abstraction: The interface/abstract class
        :param concrete: The concrete implementation (defaults to abstraction)
        :param scope: BindingScope.SIMPLE, SINGLETON, or SCOPED
        :return: Binding object
        """
        if concrete is None:
            concrete = abstraction

        binding = Binding(abstraction, concrete, scope, self)
        self._bindings[abstraction.__name__] = binding
        return binding

    def singleton(self, abstraction: Type[T], concrete: Type[T] | None = None) -> Binding:
        """
        Bind an abstraction to a concrete class that should be resolved as a singleton.

        :param abstraction: The interface/abstract class
        :param concrete: The concrete implementation (defaults to abstraction)
        :return: Binding object
        """
        return self.bind(abstraction, concrete, BindingScope.SINGLETON)

    def scoped(self, abstraction: Type[T], concrete: Type[T] | None = None) -> Binding:
        """
        Bind an abstraction to a concrete class that should be resolved in a scope.

        :param abstraction: The interface/abstract class
        :param concrete: The concrete implementation (defaults to abstraction)
        :return: Binding object
        """
        return self.bind(abstraction, concrete, BindingScope.SCOPED)

    def instance(self, abstraction: Type[T], instance: T) -> Binding:
        """
        Bind an already-created instance to an abstraction.

        :param abstraction: The interface/abstract class
        :param instance: The instance to bind
        :return: Binding object
        """
        binding = Binding(abstraction, type(instance), BindingScope.SINGLETON, self)
        binding._concrete = instance  # type: ignore[assignment]
        self._instances[abstraction.__name__] = instance
        self._bindings[abstraction.__name__] = binding
        return binding

    def make(self, cls: Type[T], *args: Any, **kwargs: Any) -> T:
        """
        Create a new instance of a class, resolving all dependencies.

        :param cls: The class to instantiate
        :param args: Positional arguments for the constructor
        :param kwargs: Keyword arguments for the constructor
        :return: New instance of the class
        """
        return self._make_impl(cls, *args, **kwargs)

    def resolve(self, cls: Type[T], *args: Any, **kwargs: Any) -> T:
        """
        Resolve a class from the container.

        If the class is bound, use the binding. Otherwise, instantiate directly.

        :param cls: The class to resolve
        :param args: Positional arguments
        :param kwargs: Keyword arguments
        :return: Resolved instance
        """
        binding = self._build_binding(cls)
        return binding.make(*args, **kwargs)

    def _build_binding(self, cls: Type[T]) -> Binding:
        """Build or retrieve a binding for the given class."""
        name = cls.__name__

        if name in self._bindings:
            return self._bindings[name]

        # Default: bind class to itself
        return self.bind(cls)

    def bound(self, name: str) -> bool:
        """
        Check if a binding exists.

        :param name: The name to check (class name)
        :return: True if bound
        """
        return name in self._bindings

    def has(self, name: str) -> bool:
        """
        Check if a binding can resolve a class.

        :param name: The name to check
        :return: True if resolvable
        """
        return name in self._bindings or name in self._instances

    def tag(self, tag_name: str, target: Union[Type, str]) -> None:
        """
        Tag a binding.

        :param tag_name: The tag name
        :param target: The binding target (class name or binding name)
        """
        if isinstance(target, str):
            target = target.__name__ if hasattr(target, '__name__') else target
        if tag_name not in self._tags:
            self._tags[tag_name] = set()
        if isinstance(target, type):
            self._tags[tag_name].add(target.__name__)
        else:
            self._tags[tag_name].add(target)

    def tagged(self, tag_name: str) -> List[Type]:
        """
        Get all classes tagged with the given tag.

        :param tag_name: The tag name
        :return: List of class names
        """
        return [
            cls for cls in self._tags.get(tag_name, [])
            if cls in self._bindings or cls in self._instances
        ]

    def make(self, cls: Type[T], *args: Any, **kwargs: Any) -> T:
        """
        Alias for resolve - create a new instance resolving dependencies.

        :param cls: The class to make
        :param args: Positional arguments
        :param kwargs: Keyword arguments
        :return: Instance with resolved dependencies
        """
        return self.resolve(cls, *args, **kwargs)

    def call(self, method: str, *args: Any, **kwargs: Any) -> Any:
        """
        Call a method on a resolved instance.

        :param method: The method name
        :param args: Positional arguments
        :param kwargs: Keyword arguments
        :return: Method return value
        """
        instance = self.resolve(kwargs.pop('cls', object))
        return getattr(instance, method)(*args, **kwargs)

    def extend(self, abstraction: Type[T], extension: Callable[..., T]) -> Binding:
        """
        Extend a binding with an extension callback.

        :param abstraction: The interface/abstract class
        :param extension: The extension callback
        :return: Binding object
        """
        binding = self.bind(abstraction)
        # Store extension to be applied during resolution
        if not hasattr(binding, '_extensions'):
            binding._extensions = []
        binding._extensions.append(extension)
        return binding

    def tag(self, tag_name: str, target: Union[Type, str]) -> None:
        """Alias for tagged bindings."""
        self._tags.setdefault(tag_name, set()).add(
            target.__name__ if isinstance(target, type) else target
        )

    def __getattr__(self, name: str) -> Any:
        """Delegate attribute access to the app if available."""
        if self._app is not None and hasattr(self._app, name):
            return getattr(self._app, name)
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")


class Binding:
    """
    A binding in the service container.

    Holds the resolution logic for a registered abstraction.
    """

    def __init__(self, abstraction: Type[T], concrete: Type[T],
                 scope: str, container: Container) -> None:
        self.abstraction = abstraction
        self.concrete = concrete
        self.scope = scope
        self.container = container
        self._extensions: List[Callable] = []
        self._concrete: Type[T] | None = None  # For instance bindings

    def make(self, *args: Any, **kwargs: Any) -> T:
        """Create an instance resolving all dependencies."""
        # Check for circular dependency
        if self.abstraction.__name__ in self.container._resolving:
            raise RuntimeError(
                f"Circular dependency detected involving {self.abstraction.__name__}"
            )

        self.container._resolving.add(self.abstraction.__name__)

        try:
            # Handle instance binding
            if self._concrete is not None:
                instance = self._concrete
            else:
                # Instantiate the concrete class
                if self.scope == BindingScope.SINGLETON:
                    # Check if already resolved
                    instance_key = self.abstraction.__name__
                    if instance_key in self.container._instances:
                        instance = self.container._instances[instance_key]
                    else:
                        instance = self._build_instance()
                        self.container._instances[instance_key] = instance
                else:
                    instance = self._build_instance()

            # Apply extensions
            for extension in getattr(self, '_extensions', []):
                instance = extension(instance, self.container)

            return instance  # type: ignore[return-value]

        finally:
            self.container._resolving.discard(self.abstraction.__name__)

    def _build_instance(self) -> T:
        """Build an instance of the concrete class with dependency injection."""
        # Get constructor parameters
        import inspect
        sig = inspect.signature(self.concrete.__init__)

        # Primitive types that should not be resolved from container
        primitive_types = {str, int, float, bool, bytes, type(None)}

        # Resolve dependencies
        resolved_kwargs: Dict[str, Any] = {}

        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue

            # Check if there's an explicit binding for this parameter type
            param_type = param.annotation if param.annotation != inspect.Parameter.empty else None

            if param_type is not None:
                # Don't auto-resolve primitive types - use defaults instead
                if param_type in primitive_types:
                    if param.default != inspect.Parameter.empty:
                        resolved_kwargs[param_name] = param.default
                else:
                    # Try to resolve the dependency
                    try:
                        resolved = self.container.resolve(param_type)
                        resolved_kwargs[param_name] = resolved
                    except Exception:
                        # If resolution fails, use default if available
                        if param.default != inspect.Parameter.empty:
                            resolved_kwargs[param_name] = param.default
            else:
                # No type hint - use default if available
                if param.default != inspect.Parameter.empty:
                    resolved_kwargs[param_name] = param.default

        return self.concrete(**resolved_kwargs)  # type: ignore[call-arg]