"""LaravelPy Controller Base Classes and Dependency Injection."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Type, Union, get_type_hints
import inspect

import sys
import os
import importlib.util

# Load core modules
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _this_dir)

spec = importlib.util.spec_from_file_location('laravelpy_container', os.path.join(_this_dir, 'container.py'))
container_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(container_mod)
Container = container_mod.Container

spec = importlib.util.spec_from_file_location('laravelpy_responses', os.path.join(_this_dir, 'responses.py'))
res_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(res_mod)
Response = res_mod.Response
JsonResponse = res_mod.JsonResponse
RedirectResponse = res_mod.RedirectResponse

spec = importlib.util.spec_from_file_location('laravelpy_application', os.path.join(_this_dir, 'application.py'))
app_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app_mod)
Application = app_mod.Application

spec = importlib.util.spec_from_file_location('laravelpy_middleware', os.path.join(_this_dir, 'middleware.py'))
mw_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mw_mod)
MiddlewarePipeline = mw_mod.MiddlewarePipeline


class Controller:
    """
    LaravelPy Base Controller.

    Provides common functionality for all controllers:
    - Middleware registration
    - Dependency injection via container
    - Helper methods for responses
    """

    def __init__(self, app: Optional[Application] = None) -> None:
        self.app = app
        self._middleware: List[Union[str, Dict[str, Any]]] = []

    def middleware(self, middleware: Union[str, List[str], Dict[str, Any]], only: Optional[List[str]] = None, except_: Optional[List[str]] = None) -> "Controller":
        """
        Register middleware for this controller.

        :param middleware: Middleware name, list of names, or config dict
        :param only: Only apply to these methods
        :param except_: Apply to all except these methods
        :return: self for chaining
        """
        if isinstance(middleware, str):
            middleware = [middleware]

        if isinstance(middleware, list):
            config = {"middleware": middleware}
            if only:
                config["only"] = only
            if except_:
                config["except"] = except_
            self._middleware.append(config)
        elif isinstance(middleware, dict):
            self._middleware.append(middleware)

        return self

    def get_middleware(self) -> List[Dict[str, Any]]:
        """Get registered middleware for this controller."""
        return self._middleware

    # Response helpers
    def response(self, content: Any = None, status: int = 200, headers: Optional[Dict[str, str]] = None) -> Response:
        """Create a basic response."""
        return Response(content=content, status=status, headers=headers)

    def json(self, data: Any, status: int = 200, headers: Optional[Dict[str, str]] = None) -> JsonResponse:
        """Create a JSON response."""
        return JsonResponse(data, status=status, headers=headers)

    def redirect(self, url: str, status: int = 302, headers: Optional[Dict[str, str]] = None) -> RedirectResponse:
        """Create a redirect response."""
        return RedirectResponse(url, status=status, headers=headers)

    def view(self, name: str, data: Optional[Dict[str, Any]] = None, status: int = 200) -> "ViewResponse":
        """Create a view response."""
        from .view import ViewResponse
        return ViewResponse(name, data or {}, status=status)

    def back(self, fallback: str = "/", status: int = 302) -> RedirectResponse:
        """Redirect back to previous location."""
        # In a real implementation, this would use session/referer
        return self.redirect(fallback, status)

    def abort(self, status: int, message: str = "") -> None:
        """Abort with an HTTP exception."""
        from .exceptions import HttpException
        raise HttpException(status_code=status, message=message or f"HTTP {status}")


class InvokableController(Controller):
    """
    Base class for invokable (single-action) controllers.

    Usage:
        class ShowProfile(InvokableController):
            def __invoke__(self, request):
                return self.view('profile')
    """

    def __invoke__(self, *args: Any, **kwargs: Any) -> Any:
        """Invoke the controller - must be implemented by subclasses."""
        raise NotImplementedError("InvokableController subclasses must implement __invoke__")


class ResourceController(Controller):
    """
    Base class for RESTful resource controllers.

    Provides standard CRUD methods that map to resource routes:
    - index()     - GET /resource
    - create()    - GET /resource/create
    - store()     - POST /resource
    - show()      - GET /resource/{id}
    - edit()      - GET /resource/{id}/edit
    - update()    - PUT/PATCH /resource/{id}
    - destroy()   - DELETE /resource/{id}
    """

    def index(self, request: Any) -> Any:
        """Display a listing of the resource."""
        return self.json({"message": "index not implemented"})

    def create(self, request: Any) -> Any:
        """Show the form for creating a new resource."""
        return self.json({"message": "create not implemented"})

    def store(self, request: Any) -> Any:
        """Store a newly created resource in storage."""
        return self.json({"message": "store not implemented"}, status=201)

    def show(self, request: Any, id: Any) -> Any:
        """Display the specified resource."""
        return self.json({"message": "show not implemented", "id": id})

    def edit(self, request: Any, id: Any) -> Any:
        """Show the form for editing the specified resource."""
        return self.json({"message": "edit not implemented", "id": id})

    def update(self, request: Any, id: Any) -> Any:
        """Update the specified resource in storage."""
        return self.json({"message": "update not implemented", "id": id})

    def destroy(self, request: Any, id: Any) -> Any:
        """Remove the specified resource from storage."""
        return self.response("", status=204)


class ControllerDispatcher:
    """
    Dispatches controller actions with dependency injection.

    Handles:
    - Controller instantiation via container
    - Method dependency injection
    - Middleware execution
    - FormRequest injection
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self.container = app.container

    def dispatch(self, controller: Union[type, Controller], method: str, request: Any, parameters: Optional[Dict[str, Any]] = None) -> Any:
        """
        Dispatch a controller action.

        :param controller: Controller class or instance
        :param method: Method name to call
        :param request: HTTP request object
        :param parameters: Route parameters (e.g., {'id': 1})
        :return: Response from controller method
        """
        # Get controller instance
        if isinstance(controller, type):
            controller_instance = self._make_controller(controller)
        else:
            controller_instance = controller

        # Set app reference if not set
        if hasattr(controller_instance, 'app') and controller_instance.app is None:
            controller_instance.app = self.app

        # Get the method
        action_method = getattr(controller_instance, method, None)
        if action_method is None:
            from .exceptions import HttpException
            raise HttpException(500, f"Controller method '{method}' not found")

        # Check if method is async
        if inspect.iscoroutinefunction(action_method):
            # For async, we'd need an event loop - delegate to async handler
            return self._dispatch_async(action_method, request, parameters or {})

        # Sync dispatch
        return self._dispatch_sync(action_method, request, parameters or {})

    def _make_controller(self, controller_class: type) -> Controller:
        """Create controller instance with dependency injection."""
        # Use container to resolve dependencies
        return self.container.make(controller_class)

    def _dispatch_sync(self, method: Callable, request: Any, parameters: Dict[str, Any]) -> Any:
        """Dispatch a synchronous controller method with DI."""
        # Get method signature
        sig = inspect.signature(method)
        type_hints = get_type_hints(method)

        # Build arguments
        kwargs = {}

        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue

            # Check route parameters first
            if param_name in parameters:
                kwargs[param_name] = parameters[param_name]
                continue

            # Check for Request type hint
            param_type = type_hints.get(param_name, param.annotation)
            if param_type and self._is_request_type(param_type):
                kwargs[param_name] = request
                continue

            # Check for FormRequest type hint
            if param_type and self._is_form_request_type(param_type):
                kwargs[param_name] = self._resolve_form_request(param_type, request)
                continue

            # Try to resolve from container
            if param_type and param_type != inspect.Parameter.empty:
                try:
                    kwargs[param_name] = self.container.resolve(param_type)
                    continue
                except Exception:
                    pass

            # Use default if available
            if param.default != inspect.Parameter.empty:
                kwargs[param_name] = param.default

        return method(**kwargs)

    async def _dispatch_async(self, method: Callable, request: Any, parameters: Dict[str, Any]) -> Any:
        """Dispatch an asynchronous controller method with DI."""
        # Get method signature
        sig = inspect.signature(method)
        type_hints = get_type_hints(method)

        # Build arguments
        kwargs = {}

        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue

            if param_name in parameters:
                kwargs[param_name] = parameters[param_name]
                continue

            param_type = type_hints.get(param_name, param.annotation)
            if param_type and self._is_request_type(param_type):
                kwargs[param_name] = request
                continue

            if param_type and self._is_form_request_type(param_type):
                kwargs[param_name] = await self._resolve_form_request_async(param_type, request)
                continue

            if param_type and param_type != inspect.Parameter.empty:
                try:
                    kwargs[param_name] = self.container.resolve(param_type)
                    continue
                except Exception:
                    pass

            if param.default != inspect.Parameter.empty:
                kwargs[param_name] = param.default

        return await method(**kwargs)

    def _is_request_type(self, type_: type) -> bool:
        """Check if a type is a Request type."""
        return type_.__name__ in ('Request', 'HttpRequest') or 'Request' in str(type_)

    def _is_form_request_type(self, type_: type) -> bool:
        """Check if a type is a FormRequest type."""
        return 'FormRequest' in str(type_) or (hasattr(type_, '__bases__') and any('FormRequest' in str(b) for b in type_.__bases__))

    def _resolve_form_request(self, form_request_class: type, request: Any) -> Any:
        """Resolve and validate a FormRequest."""
        # Instantiate the form request
        form_request = self.container.make(form_request_class)

        # Set the request data
        if hasattr(form_request, 'set_request'):
            form_request.set_request(request)

        # Run validation
        if hasattr(form_request, 'validate'):
            form_request.validate()

        return form_request

    async def _resolve_form_request_async(self, form_request_class: type, request: Any) -> Any:
        """Resolve and validate a FormRequest asynchronously."""
        form_request = self.container.make(form_request_class)

        if hasattr(form_request, 'set_request'):
            form_request.set_request(request)

        if hasattr(form_request, 'validate_async'):
            await form_request.validate_async()
        elif hasattr(form_request, 'validate'):
            form_request.validate()

        return form_request


class ControllerMiddleware:
    """
    Controller middleware handler.

    Executes controller-specific middleware before the action.
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self.pipeline = MiddlewarePipeline(app)

    def run_controller_middleware(self, controller: Controller, method: str, request: Any) -> Any:
        """Run middleware registered on the controller for a specific method."""
        middleware_configs = controller.get_middleware()

        for config in middleware_configs:
            if not self._should_apply(config, method):
                continue

            mw_names = config.get("middleware", [])
            for mw_name in mw_names:
                mw_class = self._resolve_middleware(mw_name)
                if mw_class:
                    mw_instance = mw_class() if isinstance(mw_class, type) else mw_class
                    result = mw_instance.handle(request, lambda r: r)
                    if isinstance(result, Response):
                        return result

        return request

    def _should_apply(self, config: Dict[str, Any], method: str) -> bool:
        """Check if middleware should apply to this method."""
        only = config.get("only", [])
        except_ = config.get("except", [])

        if only and method not in only:
            return False
        if except_ and method in except_:
            return False

        return True

    def _resolve_middleware(self, name: str) -> Optional[type]:
        """Resolve middleware class by name."""
        # Check global middleware
        for mw in self.pipeline._global_middleware:
            if mw.__name__ == name or mw.__name__.replace("Middleware", "") == name:
                return mw

        # Check aliases
        if name in self.pipeline._middleware_aliases:
            actual = self.pipeline._middleware_aliases[name]
            for mw in self.pipeline._global_middleware:
                if mw.__name__ == actual or mw.__name__.replace("Middleware", "") == actual:
                    return mw

        return None