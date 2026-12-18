"""Test CSRF middleware for LaravelPy."""
from typing import Any, Callable

from laravelpy_core import (
    Container,
    Route,
    Application,
    MiddlewarePipeline,
    HttpException,
    Response,
    JsonResponse,
)


def test_csrf_middleware():
    """Test the CSRF middleware implementation."""

    print("=" * 60)
    print("LaravelPy CSRF Middleware Test")
    print("=" * 60)
    print()

    # Create app
    app = Application()
    print("  Application created")

    # Create middleware pipeline
    pipeline = MiddlewarePipeline(app)
    print("  Middleware pipeline created")

    # Add CSRF middleware
    class CsrfMiddleware:
        def __init__(self) -> None:
            self.except_paths: list = []
            self.token_name: str = "csrf_token"

        def handle(self, request: Any, next_middleware: Callable) -> Any:
            method = request.method
            # Only check state-changing methods
            if method not in ("POST", "PUT", "PATCH", "DELETE"):
                return next_middleware(request)

            # Get CSRF token from request
            csrf_token = (
                request.cookies.get(self.token_name)
                or request.headers.get("X-CSRF-TOKEN")
                or request.form.get(self.token_name)
            )

            if not csrf_token:
                return JsonResponse(
                    {"error": "CSRF token missing", "message": "Unauthenticated"},
                    status=400,
                )

            # Token present - allow request
            return next_middleware(request)

    pipeline.use(CsrfMiddleware)
    print("  CsrfMiddleware added to pipeline")

    # TEST 1: GET request should skip CSRF
    print()
    print("Test 1: GET request (CSRF skipped)")
    class MockRequest:
        method = 'GET'
        path = '/'
        cookies = {}
        headers = {}
        form = {}

    request = MockRequest()
    result = pipeline.run_global_middleware(request)
    status = "PASS" if result is request else "FAIL"
    print(f"  GET through pipeline: {status}")

    # TEST 2: POST without CSRF token
    print()
    print("Test 2: POST request without CSRF token")
    post_req = MockRequest()
    post_req.method = 'POST'
    result = pipeline.run_global_middleware(post_req)
    has_400 = hasattr(result, 'status') and result.status == 400
    status = "PASS" if has_400 else "FAIL"
    print(f"  POST without token returns 400: {status}")
    if has_400:
        print(f"  Error body: {result.content}")

    # TEST 3: POST with CSRF token
    print()
    print("Test 3: POST request with CSRF token")
    post_with_token = MockRequest()
    post_with_token.method = 'POST'
    post_with_token.headers = {"X-CSRF-TOKEN": "valid_token"}
    result = pipeline.run_global_middleware(post_with_token)
    status = "PASS" if result is post_with_token else "FAIL"
    print(f"  POST with token allowed: {status}")

    # TEST 4: Route middleware integration (using app._routes directly)
    print()
    print("Test 4: Route middleware integration")

    # Set up routes via app._routes directly
    # Add CSRF middleware to the route's middleware list
    route1 = Route('GET', '/', lambda: 'Home')
    route2 = Route('POST', '/form', lambda: 'Form submitted', middleware=['csrf'])
    app._routes = [route1, route2]
    print("  Routes registered via app._routes")

    # Register the CSRF middleware alias
    pipeline.alias('csrf', 'CsrfMiddleware')
    print("  CSRF middleware alias registered")

    # Test POST to /form without CSRF through route middleware
    class FormReq:
        method = 'POST'
        path = '/form'
        cookies = {}
        headers = {}
        form = {}

    # Match route
    matched_route = None
    for r in app._routes:
        if r.matches(FormReq.method, FormReq.path):
            matched_route = r
            break

    if matched_route:
        request = FormReq()
        request.method = 'POST'
        request.path = '/form'
        result = pipeline.run_route_middleware(request, matched_route)
        has_400 = hasattr(result, 'status') and result.status == 400
        status = "PASS" if has_400 else "FAIL"
        print(f"  POST /form without CSRF returns 400: {status}")
        if has_400:
            print("  CSRF protection working via route middleware")
        else:
            print(f"  Request continued (no CSRF error): {result}")
    else:
        print("  Route not found - skipping")

    print()
    print("=" * 60)
    print("CSRF Middleware Test Complete")
    print("=" * 60)


if __name__ == "__main__":
    test_csrf_middleware()
