"""LaravelPy Core - Application, Service Container, and Kernels."""

__version__ = "0.1.0"

# Key classes available for import
from .application import Application
from .container import Container
from .routing import Route, Router
from .middleware import MiddlewarePipeline
from .http_kernel import HttpKernel, ConsoleKernel
from .responses import (
    Response,
    JsonResponse,
    RedirectResponse,
    StreamedResponse,
    DownloadResponse,
    BinaryResponse,
    ErrorResponse,
)
from .exceptions import (
    HttpException,
    NotFoundHttpException,
    MethodNotAllowedHttpException,
    ValidationException,
    AuthException,
    AuthorizationException,
)
from .controller import (
    Controller,
    InvokableController,
    ResourceController,
    ControllerDispatcher,
    ControllerMiddleware,
)
from .view import (
    ViewResponse,
    ViewFactory,
    ViewComponent,
    AnonymousComponent,
    view,
    view_exists,
    share,
    composer,
)
from .blade import (
    BladeCompiler,
    BladeTemplate,
    BladeViewFactory,
    get_blade_compiler,
    get_blade_view_factory,
    blade,
    compile_blade_file,
)
from .form_request import (
    FormRequest,
    ValidatesRequests,
    ValidationRule,
    make_rule,
)

__all__ = [
    "Application",
    "Container",
    "Route",
    "Router",
    "MiddlewarePipeline",
    "HttpKernel",
    "ConsoleKernel",
    "Response",
    "JsonResponse",
    "RedirectResponse",
    "StreamedResponse",
    "DownloadResponse",
    "BinaryResponse",
    "ErrorResponse",
    "HttpException",
    "NotFoundHttpException",
    "MethodNotAllowedHttpException",
    "ValidationException",
    "AuthException",
    "AuthorizationException",
    "Controller",
    "InvokableController",
    "ResourceController",
    "ControllerDispatcher",
    "ControllerMiddleware",
    "ViewResponse",
    "ViewFactory",
    "ViewComponent",
    "AnonymousComponent",
    "view",
    "view_exists",
    "share",
    "composer",
    "BladeCompiler",
    "BladeTemplate",
    "BladeViewFactory",
    "get_blade_compiler",
    "get_blade_view_factory",
    "blade",
    "compile_blade_file",
    "FormRequest",
    "ValidatesRequests",
    "ValidationRule",
    "make_rule",
]