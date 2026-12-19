"""LaravelPy HTTP Kernel."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

import importlib.util
import os
import sys

# Get the directory of this file to load sibling modules
_this_dir = os.path.dirname(os.path.abspath(__file__))
_parent_dir = os.path.dirname(_this_dir)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

# Load Application from sibling module
spec = importlib.util.spec_from_file_location(
    "laravelpy_application",
    os.path.join(_this_dir, "application.py"),
)
_app_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(_app_mod)
Application = _app_mod.Application

# Load Container from sibling module
spec_c = importlib.util.spec_from_file_location(
    "laravelpy_container",
    os.path.join(_this_dir, "container.py"),
)
_container_mod = importlib.util.module_from_spec(spec_c)
spec_c.loader.exec_module(_container_mod)
Container = _container_mod.Container
BindingScope = _container_mod.BindingScope

# Load Router from sibling module
spec_r = importlib.util.spec_from_file_location(
    "laravelpy_routing",
    os.path.join(_this_dir, "routing.py"),
)
_routing_mod = importlib.util.module_from_spec(spec_r)
spec_r.loader.exec_module(_routing_mod)
Router = _routing_mod.Router
Route = _routing_mod.Route

# Load MiddlewarePipeline from sibling module
spec_m = importlib.util.spec_from_file_location(
    "laravelpy_middleware",
    os.path.join(_this_dir, "middleware.py"),
)
_middleware_mod = importlib.util.module_from_spec(spec_m)
spec_m.loader.exec_module(_middleware_mod)
MiddlewarePipeline = _middleware_mod.MiddlewarePipeline

# Load Exceptions from sibling module
spec_e = importlib.util.spec_from_file_location(
    "laravelpy_exceptions",
    os.path.join(_this_dir, "exceptions.py"),
)
_exceptions_mod = importlib.util.module_from_spec(spec_e)
spec_e.loader.exec_module(_exceptions_mod)
HttpException = _exceptions_mod.HttpException
NotFoundHttpException = _exceptions_mod.NotFoundHttpException
MethodNotAllowedHttpException = _exceptions_mod.MethodNotAllowedHttpException


class HttpKernel:
    """
    LaravelPy HTTP Kernel.

    Handles the HTTP request lifecycle:
    1. Bootstrap the application
    2. Run global middleware
    3. Match route
    4. Run route middleware
    5. Execute controller
    6. Convert response
    7. Run termination middleware
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self.router: Router = Router(app)
        self.pipeline: MiddlewarePipeline = MiddlewarePipeline(app)

    def handle(self, request: Any) -> Any:
        """
        Handle an incoming HTTP request.

        :param request: The incoming Request object
        :return: The Response object
        """
        if not self.app._booted:
            self.app.boot()

        # 1. Run global middleware
        request = self.pipeline.run_global_middleware(request)

        # 2. Match route using Application's route matching (supports dict routes from app.route())
        route = self.app._match_route(request)

        if route is None:
            e = NotFoundHttpException(
                f"No route found for {request.method} {request.path}"
            )
            return self.app.handle_exception(e)

        # 3. Run route middleware
        request = self.pipeline.run_route_middleware(request, route)

        # 4. Execute controller
        try:
            response = self._dispatch_to_controller(route, request)
        except HttpException as e:
            # Pass to exception handler
            response = self.app.handle_exception(e)
            return response
        except NotFoundHttpException as e:
            # Handle NotFoundHttpException from route matching
            response = self.app.handle_exception(e)
            return response

        # 5. Convert response if needed
        response = self._prepare_response(response)

        # 6. Run termination middleware (async-aware)
        # In a real implementation, this would be handled by the ASGI server

        return response

    def _dispatch_to_controller(
        self, route: Any, request: Any
    ) -> Any:
        """Dispatch to the route's controller."""
        # Handle both Route objects and dict routes from app.route()
        if isinstance(route, dict):
            action = route.get("action")
        else:
            action = route.action

        if action is None:
            raise HttpException(500, "No action defined for route")

        # Check if action is callable
        if callable(action):
            # Try to get the class name from the action for container resolution
            controller_class = None
            method_name = "index"

            # Check if it's a method bound to an instance
            if hasattr(action, '__self__'):
                controller_class = type(action.__self__)
                method_name = action.__name__ if hasattr(action, '__name__') else "index"
            else:
                # It's a standalone function or method
                # Try to get the qualname to find the class
                qualname = getattr(action, '__qualname__', None)
                if qualname:
                    # Extract class name from qualname like "module.ClassName.method"
                    parts = qualname.split('.')
                    if len(parts) >= 2:
                        controller_class = parts[-2]

            # Try to resolve controller from container
            if controller_class:
                try:
                    controller = self.app.make(controller_class)
                    # Get method name from action
                    if hasattr(action, '__name__'):
                        method_name = action.__name__
                    method = getattr(controller, method_name, None)
                    if method is not None and callable(method):
                        # Inject dependencies (request is auto-injected)
                        return method(request)
                except Exception:
                    pass

            # Fallback: if it's a function, call it with or without request
            # This handles standalone controller functions and methods
            if callable(action):
                # Check if it's a plain function (not a bound method)
                if not hasattr(action, '__self__') or action.__self__ is None:
                    # It's a standalone function - try with request first, then without
                    try:
                        return action(request)
                    except TypeError:
                        # Function doesn't accept request parameter, call without
                        try:
                            return action()
                        except Exception:
                            pass
                    except Exception:
                        pass

            # Last resort: try calling the action with request, then without
            try:
                return action(request)
            except TypeError:
                try:
                    return action()
                except Exception:
                    pass
            except Exception:
                pass

        raise HttpException(500, f"Cannot dispatch to action: {action}")

    def _prepare_response(self, response: Any) -> Any:
        """Prepare the response for sending."""
        from laravelpy_core.responses import Response, JsonResponse
        from laravelpy_core.view import ViewResponse

        if response is None:
            return Response()

        if isinstance(response, ViewResponse):
            # ViewResponse will auto-render when converted to bytes/str
            return response

        if isinstance(response, Response):
            return response

        if isinstance(response, str):
            return Response(content=response)

        if isinstance(response, dict):
            return JsonResponse(response)

        # Try to convert to Response
        return Response(content=str(response))

    def terminate(self, request: Any, response: Any) -> None:
        """Called after the response has been sent."""
        self.app.terminate()


class ConsoleKernel:
    """
    LaravelPy Console Kernel.

    Handles Artisan CLI commands.
    """

    def __init__(self, app: Application) -> None:
        self.app = app
        self.commands: Dict[str, Any] = {}

    def handle(self, command: str, arguments: Dict[str, Any] = None) -> Any:
        """Handle a console command."""
        if arguments is None:
            arguments = {}

        # Find the command
        cmd_name = command.strip().split()[0] if command else ""

        if cmd_name in self.commands:
            cmd = self.commands[cmd_name]
            return cmd.handle(arguments)

        # Try to find as Artisan command
        from packages.laravelpy_core.artisan import Artisan
        artisan = Artisan(self.app)
        return artisan.handle(command, arguments)

    def add_command(self, command: Any) -> None:
        """Add an Artisan command."""
        name = command.name() if hasattr(command, 'name') else command.__class__.__name__.lower()
        self.commands[name] = command