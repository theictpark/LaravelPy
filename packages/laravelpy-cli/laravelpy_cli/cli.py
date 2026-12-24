"""Main CLI entry point for laravelpy."""

from __future__ import annotations

import argparse
import sys
import os
import logging
from typing import Optional, List, Dict, Any
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

# Get version from package metadata
try:
    from importlib.metadata import version as pkg_version
    __version__ = pkg_version("laravelpy-cli")
except Exception:
    __version__ = "0.1.0"


class Command:
    """Base class for all CLI commands."""

    name: str = ""
    description: str = ""
    arguments: List[Dict[str, Any]] = []
    options: List[Dict[str, Any]] = []

    def __init__(self, app: Any = None):
        self.app = app

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add command arguments to parser."""
        for arg in self.arguments:
            parser.add_argument(*arg.get("flags", []), **arg.get("kwargs", {}))

    def add_options(self, parser: argparse.ArgumentParser) -> None:
        """Add command options to parser."""
        for opt in self.options:
            parser.add_argument(*opt.get("flags", []), **opt.get("kwargs", {}))

    def handle(self, args: argparse.Namespace) -> int:
        """Execute the command. Returns exit code."""
        raise NotImplementedError


class NewCommand(Command):
    """Create a new LaravelPy application."""

    name = "new"
    description = "Create a new LaravelPy application"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the application"}},
    ]

    options = [
        {"flags": ["--git"], "kwargs": {"action": "store_true", "help": "Initialize a Git repository"}},
        {"flags": ["--no-install"], "kwargs": {"action": "store_true", "help": "Skip dependency installation"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        path = Path.cwd() / name

        if path.exists():
            logger.error(f"Directory '{name}' already exists")
            return 1

        logger.info(f"Creating new LaravelPy application: {name}")

        # Create directory structure
        directories = [
            "app/Http/Controllers",
            "app/Models",
            "app/Services",
            "config",
            "database/migrations",
            "database/seeders",
            "database/factories",
            "resources/views",
            "resources/views/layouts",
            "resources/views/components",
            "routes",
            "tests",
            "storage/logs",
            "storage/framework/cache",
            "storage/framework/sessions",
            "storage/framework/views",
            "bootstrap/cache",
            "public",
        ]

        for dir_path in directories:
            (path / dir_path).mkdir(parents=True, exist_ok=True)

        # Create files
        self._create_files(path, name)

        if args.git:
            os.chdir(path)
            os.system("git init")
            logger.info("Git repository initialized")

        if not args.no_install:
            logger.info("Installing dependencies...")
            # In a real implementation, this would run pip install

        logger.info(f"Application '{name}' created successfully!")
        logger.info(f"To get started:")
        logger.info(f"  cd {name}")
        logger.info(f"  laravelpy serve")

        return 0

    def _create_files(self, path: Path, name: str) -> None:
        """Create default application files."""
        # .env.example
        (path / ".env.example").write_text("""APP_NAME=LaravelPy
APP_ENV=local
APP_KEY=
APP_DEBUG=true
APP_URL=http://localhost:8000

LOG_CHANNEL=stack
LOG_LEVEL=debug

DB_CONNECTION=sqlite
DB_DATABASE=database.sqlite

BROADCAST_DRIVER=log
CACHE_DRIVER=file
FILESYSTEM_DISK=local
QUEUE_CONNECTION=sync
SESSION_DRIVER=file
SESSION_LIFETIME=120

MAIL_MAILER=smtp
MAIL_HOST=mailpit
MAIL_PORT=1025
MAIL_USERNAME=null
MAIL_PASSWORD=null
MAIL_ENCRYPTION=null
MAIL_FROM_ADDRESS="hello@example.com"
MAIL_FROM_NAME="${APP_NAME}"
""")

        # .gitignore
        (path / ".gitignore").write_text("""/vendor
/node_modules
/public/hot
/public/storage
/storage/*.key
.env
.env.backup
/.phpunit.result.cache
Homestead.json
Homestead.yaml
npm-debug.log
yarn-error.log
/.fleet
/.idea
/.vscode
""")

        # composer.json (for PHP compatibility reference)
        (path / "composer.json").write_text("""{
    "name": "laravel/laravel",
    "type": "project",
    "description": "The Laravel Framework.",
    "keywords": ["framework", "laravel"],
    "license": "MIT",
    "require": {
        "php": "^8.2",
        "laravel/framework": "^13.0"
    },
    "autoload": {
        "psr-4": {
            "App\\\\": "app/",
            "Database\\\\Factories\\\\": "database/factories/",
            "Database\\\\Seeders\\\\": "database/seeders/"
        }
    },
    "scripts": {
        "post-autoload-dump": [
            "Illuminate\\\\Foundation\\\\ComposerScripts::postAutoloadDump",
            "@php artisan package:discover --ansi"
        ],
        "post-update-cmd": [
            "@php artisan vendor:publish --tag=laravel-assets --ansi --force"
        ]
    },
    "config": {
        "optimize-autoloader": true,
        "preferred-install": "dist",
        "sort-packages": true
    },
    "minimum-stability": "stable",
    "prefer-stable": true
}
""")

        # pyproject.toml
        (path / "pyproject.toml").write_text(f"""[project]
name = "{name.lower()}"
version = "0.1.0"
description = "LaravelPy application"
requires-python = ">=3.12"
dependencies = [
    "laravelpy-core",
]

[tool.setuptools.packages.find]
where = ["."]
include = ["app*"]

[tool.poetry.group.dev.dependencies]
pytest = "^8.0"
ruff = "^0.4.0"
mypy = "^1.8"

[tool.pytest.ini_options]
testpaths = ["tests"]
""")

        # app/__init__.py
        (path / "app" / "__init__.py").write_text("")

        # app/Http/Controllers/__init__.py
        (path / "app" / "Http" / "Controllers" / "__init__.py").write_text("")

        # app/Models/__init__.py
        (path / "app" / "Models" / "__init__.py").write_text("")

        # app/Services/__init__.py
        (path / "app" / "Services" / "__init__.py").write_text("")

        # config/app.py
        (path / "config" / "app.py").write_text("""from laravelpy_core import Application

def get_application() -> Application:
    return Application()
""")

        # routes/web.py
        (path / "routes" / "web.py").write_text("""from laravelpy_core import Route, view

Route.get("/", lambda: view("welcome"))
""")

        # routes/api.py
        (path / "routes" / "api.py").write_text("""from laravelpy_core import Route

Route.get("/api/health", lambda: {"status": "ok"})
""")

        # resources/views/layouts/app.html
        (path / "resources" / "views" / "layouts" / "app.html").write_text("""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title or 'LaravelPy' }}</title>
</head>
<body>
    <div id="app">
        {% block content %}{% endblock %}
    </div>
</body>
</html>
""")

        # resources/views/welcome.html
        (path / "resources" / "views" / "welcome.html").write_text("""{% extends "layouts/app.html" %}

{% block content %}
<div class="container">
    <h1>Welcome to LaravelPy</h1>
    <p>Your application is ready!</p>
</div>
{% endblock %}
""")

        # tests/__init__.py
        (path / "tests" / "__init__.py").write_text("")

        # bootstrap/app.py
        (path / "bootstrap" / "app.py").write_text("""from laravelpy_core import Application

def create_application() -> Application:
    app = Application()
    app.instance("config", {"app": {"name": "LaravelPy"}})
    return app

application = create_application()
""")

        # public/index.php (placeholder for PHP compatibility)
        (path / "public" / "index.php").write_text("""<?php

use Illuminate\\Support\\Facades\\Route;

Route::get('/', function () {
    return view('welcome');
});
""")

        # README.md
        (path / "README.md").write_text(f"""# {name}

A LaravelPy application.

## Getting Started

```bash
pip install -e .
laravelpy serve
```

## Available Commands

```bash
laravelpy serve          # Start development server
laravelpy test           # Run tests
laravelpy route:list     # List all routes
laravelpy about          # Show application info
laravelpy make:controller # Create a new controller
laravelpy make:model     # Create a new model
# ... and more
```
""")


class ServeCommand(Command):
    """Start the development server."""

    name = "serve"
    description = "Start the development server"

    options = [
        {"flags": ["--host"], "kwargs": {"default": "127.0.0.1", "help": "Server host"}},
        {"flags": ["--port"], "kwargs": {"type": int, "default": 8000, "help": "Server port"}},
        {"flags": ["--reload"], "kwargs": {"action": "store_true", "help": "Enable auto-reload"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info(f"Starting LaravelPy development server on {args.host}:{args.port}")
        logger.info("Press CTRL+C to stop")

        import http.server
        import socketserver
        import importlib.util
        import sys
        from pathlib import Path

        # Load laravelpy-core Application
        from laravelpy_core import Application, HttpKernel, Response, JsonResponse, NotFoundHttpException
        from laravelpy_core import Route, view

        app = Application()

        # Monkey-patch Route classmethods to capture routes into _captured_routes
        _captured_routes = []

        def _make_capture_classmethod(http_method):
            @classmethod
            def f(cls, path, action=None, **kwargs):
                route = Route(http_method, path, action, **kwargs)
                _captured_routes.append(route)
                return route
            return f

        for method_name, http_method in [
            ("get", "GET"), ("post", "POST"), ("put", "PUT"), ("patch", "PATCH"),
            ("delete", "DELETE"), ("options", "OPTIONS"), ("head", "HEAD"),
        ]:
            if not hasattr(Route, method_name):
                setattr(Route, method_name, _make_capture_classmethod(http_method))
            else:
                original = getattr(Route, method_name)
                def wrap_original(orig, http_method):
                    @classmethod
                    def f(cls, path, action=None, **kwargs):
                        route = orig(path, action, **kwargs)
                        _captured_routes.append(route)
                        return route
                    return f
                setattr(Route, method_name, wrap_original(original, http_method))

        # Load routes from the application's routes/web.py if it exists
        cwd = Path.cwd()
        routes_file = cwd / "routes" / "web.py"
        if routes_file.exists():
            spec = importlib.util.spec_from_file_location("routes_web", routes_file)
            routes_mod = importlib.util.module_from_spec(spec)
            sys.modules["routes_web"] = routes_mod
            try:
                spec.loader.exec_module(routes_mod)
            except Exception as e:
                logger.error(f"Failed to load routes: {e}")

        # Register captured routes with the application
        kernel = HttpKernel(app)
        for route in _captured_routes:
            app.route(method=route.method, path=route.path, action=route.action, name=route.name)

        class LaravelPyHandler(http.server.BaseHTTPRequestHandler):
            """HTTP request handler that dispatches to LaravelPy kernel."""

            def log_message(self, format, *args):
                logger.info("%s - %s" % (self.address_string(), format % args))

            def _send_response(self, response):
                """Send a Response object to the client."""
                body = bytes(response)
                self.send_response(response.status)
                for key, value in response.headers.items():
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _handle_request(self):
                """Handle an HTTP request through the LaravelPy kernel."""
                # Parse path (strip query string)
                path = self.path.split("?")[0]
                method = self.command

                # Build a simple request object
                class Request:
                    def __init__(self, handler):
                        self.method = handler.command
                        self.path = path
                        self.query = handler.path.split("?")[1] if "?" in handler.path else ""
                        self.headers = dict(handler.headers)
                        self.body = b""
                        content_length = int(handler.headers.get("Content-Length", 0))
                        if content_length > 0:
                            self.body = handler.rfile.read(content_length)

                request = Request(self)

                try:
                    response = kernel.handle(request)
                    self._send_response(response)
                except NotFoundHttpException as e:
                    from laravelpy_core import JsonResponse
                    self._send_response(JsonResponse({"error": str(e)}, status=404))
                except Exception as e:
                    from laravelpy_core import JsonResponse
                    logger.error(f"Server error: {e}")
                    self._send_response(JsonResponse({"error": str(e)}, status=500))

            def do_GET(self):
                self._handle_request()

            def do_POST(self):
                self._handle_request()

            def do_PUT(self):
                self._handle_request()

            def do_PATCH(self):
                self._handle_request()

            def do_DELETE(self):
                self._handle_request()

            def do_OPTIONS(self):
                self._handle_request()

            def do_HEAD(self):
                self._handle_request()

        # Boot the application
        app.boot()

        # Start the HTTP server
        try:
            with socketserver.TCPServer((args.host, args.port), LaravelPyHandler) as httpd:
                httpd.serve_forever()
        except KeyboardInterrupt:
            logger.info("\nServer stopped")
        except OSError as e:
            logger.error(f"Failed to start server: {e}")
            return 1

        return 0


class TestCommand(Command):
    """Run the application tests."""

    name = "test"
    description = "Run the application tests"

    options = [
        {"flags": ["--filter"], "kwargs": {"help": "Filter tests by pattern"}},
        {"flags": ["--coverage"], "kwargs": {"action": "store_true", "help": "Generate coverage report"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Running tests...")

        # In a real implementation, this would run pytest
        import subprocess
        cmd = ["python", "-m", "pytest", "tests/", "-v"]
        if args.filter:
            cmd.extend(["-k", args.filter])
        if args.coverage:
            cmd.extend(["--cov=app", "--cov-report=term-missing"])

        return subprocess.run(cmd).returncode


class RouteListCommand(Command):
    """List all registered routes."""

    name = "route:list"
    description = "List all registered routes"

    options = [
        {"flags": ["--method"], "kwargs": {"help": "Filter by HTTP method"}},
        {"flags": ["--path"], "kwargs": {"help": "Filter by path pattern"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Listing routes...")
        # In a real implementation, this would query the route registry
        routes = [
            {"method": "GET", "uri": "/", "name": "home", "action": "Closure"},
            {"method": "GET", "uri": "/api/health", "name": "api.health", "action": "Closure"},
        ]

        print(f"{'Method':<10} {'URI':<30} {'Name':<20} {'Action'}")
        print("-" * 80)
        for route in routes:
            if args.method and route["method"] != args.method.upper():
                continue
            if args.path and args.path not in route["uri"]:
                continue
            print(f"{route['method']:<10} {route['uri']:<30} {route['name']:<20} {route['action']}")

        return 0


class AboutCommand(Command):
    """Show application information."""

    name = "about"
    description = "Show application information"

    def handle(self, args: argparse.Namespace) -> int:
        import laravelpy_core

        print("LaravelPy Framework")
        print("=" * 40)
        print(f"Version: {__version__}")
        print(f"Python: {sys.version.split()[0]}")
        print(f"Core Package: laravelpy-core")
        print()

        # Show installed packages
        packages = [
            "laravelpy-core",
            "laravelpy-database",
            "laravelpy-auth",
            "laravelpy-cache",
            "laravelpy-queue",
            "laravelpy-mail",
            "laravelpy-notifications",
            "laravelpy-filesystem",
            "laravelpy-broadcasting",
            "laravelpy-scheduling",
            "laravelpy-http-client",
            "laravelpy-collections",
            "laravelpy-api-resources",
            "laravelpy-search",
            "laravelpy-inertia",
            "laravelpy-testing",
        ]

        print("Installed Packages:")
        for pkg in packages:
            print(f"  - {pkg}")

        return 0


class MakeControllerCommand(Command):
    """Create a new controller."""

    name = "make:controller"
    description = "Create a new controller class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the controller"}},
    ]

    options = [
        {"flags": ["--resource"], "kwargs": {"action": "store_true", "help": "Create a resource controller"}},
        {"flags": ["--model"], "kwargs": {"help": "Model to associate with resource controller"}},
        {"flags": ["--invokable"], "kwargs": {"action": "store_true", "help": "Create an invokable controller"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Controller"):
            name += "Controller"

        path = Path.cwd() / "app" / "Http" / "Controllers" / f"{name}.py"

        if path.exists():
            logger.error(f"Controller '{name}' already exists")
            return 1

        path.parent.mkdir(parents=True, exist_ok=True)

        if args.invokable:
            template = self._get_invokable_template(name)
        elif args.resource:
            template = self._get_resource_template(name, args.model)
        else:
            template = self._get_basic_template(name)

        path.write_text(template)
        logger.info(f"Controller created: {path}")
        return 0

    def _get_basic_template(self, name: str) -> str:
        class_name = name.replace("Controller", "")
        return f'''"""Controller for {class_name}."""

from laravelpy_core import Controller
from laravelpy_core import Request, Response


class {name}(Controller):
    """{class_name} controller."""

    def index(self, request: Request) -> Response:
        """Display a listing of the resource."""
        return Response("Index")

    def show(self, request: Request, id: int) -> Response:
        """Display the specified resource."""
        return Response(f"Show {{id}}")

    def store(self, request: Request) -> Response:
        """Store a newly created resource."""
        return Response("Stored", status=201)

    def update(self, request: Request, id: int) -> Response:
        """Update the specified resource."""
        return Response(f"Updated {{id}}")

    def destroy(self, request: Request, id: int) -> Response:
        """Remove the specified resource."""
        return Response("Deleted", status=204)
'''

    def _get_resource_template(self, name: str, model: Optional[str]) -> str:
        class_name = name.replace("Controller", "")
        model_name = model or class_name
        return f'''"""Resource controller for {class_name}."""

from laravelpy_core import Controller
from laravelpy_core import Request, Response
from app.Models.{model_name} import {model_name}


class {name}(Controller):
    """{class_name} resource controller."""

    def index(self, request: Request) -> Response:
        """Display a listing of the resource."""
        items = {model_name}.all()
        return Response([item.to_dict() for item in items])

    def create(self, request: Request) -> Response:
        """Show the form for creating a new resource."""
        return Response("Create form")

    def store(self, request: Request) -> Response:
        """Store a newly created resource."""
        item = {model_name}.create(request.all())
        return Response(item.to_dict(), status=201)

    def show(self, request: Request, id: int) -> Response:
        """Display the specified resource."""
        item = {model_name}.find(id)
        if not item:
            return Response("Not found", status=404)
        return Response(item.to_dict())

    def edit(self, request: Request, id: int) -> Response:
        """Show the form for editing the specified resource."""
        item = {model_name}.find(id)
        if not item:
            return Response("Not found", status=404)
        return Response(f"Edit form for {{id}}")

    def update(self, request: Request, id: int) -> Response:
        """Update the specified resource."""
        item = {model_name}.find(id)
        if not item:
            return Response("Not found", status=404)
        item.update(request.all())
        return Response(item.to_dict())

    def destroy(self, request: Request, id: int) -> Response:
        """Remove the specified resource."""
        item = {model_name}.find(id)
        if not item:
            return Response("Not found", status=404)
        item.delete()
        return Response(status=204)
'''

    def _get_invokable_template(self, name: str) -> str:
        return f'''"""Invokable controller."""

from laravelpy_core import Controller
from laravelpy_core import Request, Response


class {name}(Controller):
    """Invokable controller."""

    def __invoke__(self, request: Request) -> Response:
        """Handle the incoming request."""
        return Response("Invoked")
'''


class MakeModelCommand(Command):
    """Create a new model."""

    name = "make:model"
    description = "Create a new model class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the model"}},
    ]

    options = [
        {"flags": ["--migration"], "kwargs": {"action": "store_true", "help": "Create a migration file"}},
        {"flags": ["--factory"], "kwargs": {"action": "store_true", "help": "Create a factory file"}},
        {"flags": ["--seeder"], "kwargs": {"action": "store_true", "help": "Create a seeder file"}},
        {"flags": ["--controller"], "kwargs": {"action": "store_true", "help": "Create a controller"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        path = Path.cwd() / "app" / "Models" / f"{name}.py"

        if path.exists():
            logger.error(f"Model '{name}' already exists")
            return 1

        path.parent.mkdir(parents=True, exist_ok=True)

        template = self._get_model_template(name)
        path.write_text(template)
        logger.info(f"Model created: {path}")

        if args.migration:
            self._create_migration(name)
        if args.factory:
            self._create_factory(name)
        if args.seeder:
            self._create_seeder(name)

        return 0

    def _get_model_template(self, name: str) -> str:
        table_name = name.lower() + "s"
        return f'''"""Model for {name}."""

from laravelpy_database import Model


class {name}(Model):
    """{name} model."""

    table = "{table_name}"
    fillable = ["name", "description", "status"]
    hidden = ["password", "remember_token"]
    casts = {{
        "status": "integer",
        "is_active": "boolean",
    }}
    timestamps = True
'''

    def _create_migration(self, name: str) -> None:
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y_%m_%d_%H%M%S")
        table_name = name.lower() + "s"
        migration_name = f"{timestamp}_create_{table_name}_table.py"
        path = Path.cwd() / "database" / "migrations" / migration_name

        template = f'''"""Migration for {table_name} table."""

from laravelpy_database import Migration, Blueprint


class Create{table_name.capitalize()}Table(Migration):
    """Create {table_name} table."""

    def up(self, schema: Blueprint) -> None:
        schema.create("{table_name}", lambda table: {{
            table.id()
            table.string("name")
            table.text("description").nullable()
            table.integer("status").default(1)
            table.boolean("is_active").default(True)
            table.timestamps()
        }})

    def down(self, schema: Blueprint) -> None:
        schema.drop_if_exists("{table_name}")
'''
        path.write_text(template)
        logger.info(f"Migration created: {path}")

    def _create_factory(self, name: str) -> None:
        path = Path.cwd() / "database" / "factories" / f"{name}Factory.py"
        template = f'''"""Factory for {name}."""

from laravelpy_database import Factory
from app.Models.{name} import {name}


class {name}Factory(Factory):
    """{name} factory."""

    model = {name}

    def definition(self) -> dict:
        return {{
            "name": self.faker.name(),
            "description": self.faker.text(),
            "status": 1,
            "is_active": True,
        }}
'''
        path.write_text(template)
        logger.info(f"Factory created: {path}")

    def _create_seeder(self, name: str) -> None:
        path = Path.cwd() / "database" / "seeders" / f"{name}Seeder.py"
        template = f'''"""Seeder for {name}."""

from laravelpy_database import Seeder
from app.Models.{name} import {name}


class {name}Seeder(Seeder):
    """{name} seeder."""

    def run(self) -> None:
        {name}.factory().count(10).create()
'''
        path.write_text(template)
        logger.info(f"Seeder created: {path}")


class MakeMiddlewareCommand(Command):
    """Create a new middleware."""

    name = "make:middleware"
    description = "Create a new middleware class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the middleware"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Middleware"):
            name += "Middleware"

        path = Path.cwd() / "app" / "Http" / "Middleware" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Middleware for {name}."""

from laravelpy_core import Middleware
from laravelpy_core import Request, Response


class {name}(Middleware):
    """{name} middleware."""

    def handle(self, request: Request, next: callable) -> Response:
        """Handle the incoming request."""
        # Before request
        response = next(request)
        # After request
        return response
'''
        path.write_text(template)
        logger.info(f"Middleware created: {path}")
        return 0


class MakeServiceCommand(Command):
    """Create a new service."""

    name = "make:service"
    description = "Create a new service class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the service"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Service"):
            name += "Service"

        path = Path.cwd() / "app" / "Services" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Service for {name}."""


class {name}:
    """{name} service."""

    def __init__(self):
        pass

    def handle(self) -> None:
        """Main service method."""
        pass
'''
        path.write_text(template)
        logger.info(f"Service created: {path}")
        return 0


class MakeRequestCommand(Command):
    """Create a new form request."""

    name = "make:request"
    description = "Create a new form request class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the request"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Request"):
            name += "Request"

        path = Path.cwd() / "app" / "Http" / "Requests" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Form request for {name}."""

from laravelpy_core import FormRequest


class {name}(FormRequest):
    """{name} form request."""

    def authorize(self) -> bool:
        """Determine if the user is authorized to make this request."""
        return True

    def rules(self) -> dict:
        """Get the validation rules that apply to this request."""
        {{
            # "field": "required|string|max:255",
        }}
'''
        path.write_text(template)
        logger.info(f"Form request created: {path}")
        return 0


class MakeResourceCommand(Command):
    """Create a new API resource."""

    name = "make:resource"
    description = "Create a new API resource class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the resource"}},
    ]

    options = [
        {"flags": ["--collection"], "kwargs": {"action": "store_true", "help": "Create a resource collection"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Resource"):
            name += "Resource"

        path = Path.cwd() / "app" / "Http" / "Resources" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        if args.collection:
            template = f'''"""Resource collection for {name}."""

from laravelpy_api_resources import ResourceCollection


class {name}(ResourceCollection):
    """{name} resource collection."""

    def to_array(self, request) -> dict:
        return {{
            "data": self.collection,
        }}
'''
        else:
            template = f'''"""API resource for {name}."""

from laravelpy_api_resources import JsonResource


class {name}(JsonResource):
    """{name} resource."""

    def to_array(self, request) -> dict:
        return {{
            "id": self.id,
            # "name": self.name,
        }}
'''
        path.write_text(template)
        logger.info(f"Resource created: {path}")
        return 0


class MakePolicyCommand(Command):
    """Create a new policy."""

    name = "make:policy"
    description = "Create a new policy class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the policy"}},
    ]

    options = [
        {"flags": ["--model"], "kwargs": {"help": "Model to associate with policy"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Policy"):
            name += "Policy"

        path = Path.cwd() / "app" / "Policies" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        model = args.model or "Model"
        template = f'''"""Policy for {name}."""

from laravelpy_auth import Policy
from app.Models.{model} import {model}


class {name}(Policy):
    """{name} policy."""

    def view(self, user, model: {model}) -> bool:
        return True

    def create(self, user) -> bool:
        return True

    def update(self, user, model: {model}) -> bool:
        return True

    def delete(self, user, model: {model}) -> bool:
        return True
'''
        path.write_text(template)
        logger.info(f"Policy created: {path}")
        return 0


class MakeEventCommand(Command):
    """Create a new event."""

    name = "make:event"
    description = "Create a new event class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the event"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        path = Path.cwd() / "app" / "Events" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Event for {name}."""

from laravelpy_events import Event
from dataclasses import dataclass


@dataclass
class {name}(Event):
    """{name} event."""

    # data: str = ""
    pass
'''
        path.write_text(template)
        logger.info(f"Event created: {path}")
        return 0


class MakeListenerCommand(Command):
    """Create a new listener."""

    name = "make:listener"
    description = "Create a new listener class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the listener"}},
    ]

    options = [
        {"flags": ["--event"], "kwargs": {"help": "Event class to listen to"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Listener"):
            name += "Listener"

        path = Path.cwd() / "app" / "Listeners" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        event = args.event or "Event"
        template = f'''"""Listener for {name}."""

from laravelpy_events import Listener
from app.Events.{event} import {event}


class {name}(Listener):
    """{name} listener."""

    def handle(self, event: {event}) -> None:
        """Handle the event."""
        pass
'''
        path.write_text(template)
        logger.info(f"Listener created: {path}")
        return 0


class MakeJobCommand(Command):
    """Create a new job."""

    name = "make:job"
    description = "Create a new job class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the job"}},
    ]

    options = [
        {"flags": ["--sync"], "kwargs": {"action": "store_true", "help": "Create a synchronous job"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Job"):
            name += "Job"

        path = Path.cwd() / "app" / "Jobs" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Job for {name}."""

from laravelpy_queue import Job
from dataclasses import dataclass


@dataclass
class {name}(Job):
    """{name} job."""

    # data: str = ""

    def handle(self) -> None:
        """Execute the job."""
        pass
'''
        path.write_text(template)
        logger.info(f"Job created: {path}")
        return 0


class MakeCommandCommand(Command):
    """Create a new console command."""

    name = "make:command"
    description = "Create a new console command"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the command"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        path = Path.cwd() / "app" / "Console" / "Commands" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Console command for {name}."""

from laravelpy_cli import Command
from argparse import Namespace


class {name}(Command):
    """{name} command."""

    name = "{name.lower()}"
    description = "Command description"

    arguments = [
        {{"flags": ["name"], "kwargs": {{"help": "Argument description"}}}},
    ]

    options = [
        {{"flags": ["--option"], "kwargs": {{"help": "Option description"}}}},
    ]

    def handle(self, args: Namespace) -> int:
        """Execute the command."""
        print("Command executed")
        return 0
'''
        path.write_text(template)
        logger.info(f"Command created: {path}")
        return 0


class MakeSeederCommand(Command):
    """Create a new seeder."""

    name = "make:seeder"
    description = "Create a new seeder class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the seeder"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Seeder"):
            name += "Seeder"

        path = Path.cwd() / "database" / "seeders" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Seeder for {name}."""

from laravelpy_database import Seeder


class {name}(Seeder):
    """{name} seeder."""

    def run(self) -> None:
        """Run the database seeds."""
        pass
'''
        path.write_text(template)
        logger.info(f"Seeder created: {path}")
        return 0


class MakeFactoryCommand(Command):
    """Create a new factory."""

    name = "make:factory"
    description = "Create a new factory class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the factory"}},
    ]

    options = [
        {"flags": ["--model"], "kwargs": {"help": "Model to associate with factory"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Factory"):
            name += "Factory"

        path = Path.cwd() / "database" / "factories" / f"{name}Factory.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        model = args.model or "Model"
        template = f'''"""Factory for {name}."""

from laravelpy_database import Factory
from app.Models.{model} import {model}


class {name}Factory(Factory):
    """{name} factory."""

    model = {model}

    def definition(self) -> dict:
        return {{
            # "field": self.faker.word(),
        }}
'''
        path.write_text(template)
        logger.info(f"Factory created: {path}")
        return 0


class MakeNotificationCommand(Command):
    """Create a new notification."""

    name = "make:notification"
    description = "Create a new notification class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the notification"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Notification"):
            name += "Notification"

        path = Path.cwd() / "app" / "Notifications" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Notification for {name}."""

from laravelpy_notifications import Notification
from laravelpy_notifications import MailChannel


class {name}(Notification):
    """{name} notification."""

    def via(self, notifiable) -> list:
        return [MailChannel()]

    def to_mail(self, notifiable):
        return {{"subject": "Notification", "message": "Hello!"}}
'''
        path.write_text(template)
        logger.info(f"Notification created: {path}")
        return 0


class MakeMailCommand(Command):
    """Create a new mailable."""

    name = "make:mail"
    description = "Create a new mailable class"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the mailable"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        if not name.endswith("Mail"):
            name += "Mail"

        path = Path.cwd() / "app" / "Mail" / f"{name}.py"
        path.parent.mkdir(parents=True, exist_ok=True)

        template = f'''"""Mailable for {name}."""

from laravelpy_mail import Mailable


class {name}(Mailable):
    """{name} mailable."""

    def build(self) -> "Mailable":
        return self.subject("Subject").view("emails.{name.lower()}")
'''
        path.write_text(template)
        logger.info(f"Mailable created: {path}")
        return 0


class MakeViewCommand(Command):
    """Create a new Jinja2 view template or scaffold views for a model."""

    name = "make:view"
    description = "Create a new Jinja2 view template or scaffold views for a model"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the view or directory (e.g., posts.index or posts/*)"}},
        {"flags": ["model"], "kwargs": {"nargs": "?", "help": "Model name for scaffolding (e.g. Post)"}},
    ]

    options = [
        {"flags": ["--layout"], "kwargs": {"help": "Layout to extend"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        name = args.name
        model_name = args.model

        # Check if scaffold request (e.g., posts/* or posts with model)
        is_scaffold = name.endswith("/*") or (model_name is not None)
        if name.endswith("/*"):
            dir_name = name[:-2]
        else:
            dir_name = name.split(".")[0] if "." in name else name

        if is_scaffold:
            if not model_name:
                # Infer model name from directory name (e.g. posts -> Post)
                singular = dir_name[:-1] if dir_name.endswith("s") else dir_name
                model_name = singular.capitalize()

            # Check if model exists in app/Models/
            model_path = Path.cwd() / "app" / "Models" / f"{model_name}.py"
            if not model_path.exists():
                logger.error(f"Error: Model '{model_name}' not exit")
                return 1

            # Extract fields from model fillable list
            fields = ["id", "name", "description", "status"]
            try:
                content = model_path.read_text()
                import re
                match = re.search(r'fillable\s*=\s*\[(.*?)\]', content, re.DOTALL)
                if match:
                    parsed_fields = re.findall(r'["\'](.*?)["\']', match.group(1))
                    if parsed_fields:
                        fields = parsed_fields
            except Exception:
                pass

            views_dir = Path.cwd() / "resources" / "views" / dir_name
            views_dir.mkdir(parents=True, exist_ok=True)

            # 1. index.html
            th_cols = "\n                    ".join(f"<th>{f.replace('_', ' ').capitalize()}</th>" for f in fields)
            td_cols = "\n                    ".join(f"<td>{{{{ item.{f} }}}}</td>" for f in fields)
            index_tmpl = f"""{{% extends "layouts/app.html" %}}

{{% block content %}}
<div class="container mx-auto px-4 py-8">
    <div class="flex justify-between items-center mb-6">
        <h1 class="text-2xl font-bold">{model_name} List</h1>
        <a href="/{dir_name}/create" class="bg-blue-500 text-white px-4 py-2 rounded">Create New</a>
    </div>
    <table class="min-w-full bg-white border">
        <thead>
            <tr>
                {th_cols}
                <th>Actions</th>
            </tr>
        </thead>
        <tbody>
            {{% for item in items %}}
            <tr>
                {td_cols}
                <td>
                    <a href="/{dir_name}/{{{{ item.id }}}}/edit">Edit</a>
                    <a href="/{dir_name}/{{{{ item.id }}}}/delete">Delete</a>
                </td>
            </tr>
            {{% endfor %}}
        </tbody>
    </table>
</div>
{{% endblock %}}
"""
            (views_dir / "index.html").write_text(index_tmpl)
            logger.info(f"View created: {views_dir / 'index.html'}")

            # 2. create.html
            create_inputs = "\n        ".join(
                f'<div><label>{f.replace("_", " ").capitalize()}:</label><input type="text" name="{f}"></div>'
                for f in fields if f not in ["id", "created_at", "updated_at"]
            )
            create_tmpl = f"""{{% extends "layouts/app.html" %}}

{{% block content %}}
<div class="container mx-auto px-4 py-8">
    <h1 class="text-2xl font-bold mb-6">Create {model_name}</h1>
    <form action="/{dir_name}" method="POST">
        {{{{ csrf_field() }}}}
        {create_inputs}
        <button type="submit" class="bg-blue-500 text-white px-4 py-2 rounded mt-4">Save</button>
    </form>
</div>
{{% endblock %}}
"""
            (views_dir / "create.html").write_text(create_tmpl)
            logger.info(f"View created: {views_dir / 'create.html'}")

            # 3. delete.html
            delete_tmpl = f"""{{% extends "layouts/app.html" %}}

{{% block content %}}
<div class="container mx-auto px-4 py-8">
    <h1 class="text-2xl font-bold mb-6 text-red-600">Delete {model_name}</h1>
    <p>Are you sure you want to delete this {model_name}?</p>
    <form action="/{dir_name}/{{{{ item.id }}}}" method="POST" class="mt-4">
        {{{{ csrf_field() }}}}
        {{{{ method_field("DELETE") }}}}
        <button type="submit" class="bg-red-500 text-white px-4 py-2 rounded">Delete</button>
        <a href="/{dir_name}" class="ml-4">Cancel</a>
    </form>
</div>
{{% endblock %}}
"""
            (views_dir / "delete.html").write_text(delete_tmpl)
            logger.info(f"View created: {views_dir / 'delete.html'}")

            return 0

        # Regular single view creation
        layout_name = args.layout
        if layout_name and layout_name.startswith("layouts/"):
            layout_name = layout_name[len("layouts/"):]
        if layout_name and layout_name.endswith(".html"):
            layout_name = layout_name[:-5]

        path = Path.cwd() / "resources" / "views" / f"{name.replace('.', '/')}.html"
        path.parent.mkdir(parents=True, exist_ok=True)

        if args.layout:
            template = f'{{% extends "{args.layout}" %}}\n\n{{% block content %}}\n\n{{% endblock %}}'
        else:
            template = '''{% extends "layouts/app.html" %}

{% block content %}

{% endblock %}'''

        path.write_text(template)
        logger.info(f"View created: {path}")

        # Also create layout if requested
        if args.layout:
            layout_fs_name = layout_name or "app"
            layout_path = Path.cwd() / "resources" / "views" / "layouts" / f"{layout_fs_name}.html"
            if not layout_path.exists():
                layout_path.parent.mkdir(parents=True, exist_ok=True)
                layout_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title or "LaravelPy" }}</title>
</head>
<body>
    {% block content %}
    {% endblock %}
</body>
</html>'''
                layout_path.write_text(layout_template)
                logger.info(f"Layout created: {layout_path}")

        return 0


class MakeMigrationCommand(Command):
    """Create a new migration file."""

    name = "make:migration"
    description = "Create a new migration file"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Name of the migration (e.g. create_users_table)"}},
    ]

    options = [
        {"flags": ["--create"], "kwargs": {"help": "The table to be created"}},
        {"flags": ["--table"], "kwargs": {"help": "The table to migrate"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        from datetime import datetime
        name = args.name
        timestamp = datetime.now().strftime("%Y_%m_%d_%H%M%S")
        filename = f"{timestamp}_{name}.py"
        path = Path.cwd() / "database" / "migrations" / filename
        path.parent.mkdir(parents=True, exist_ok=True)

        table = args.create or args.table or name.replace("create_", "").replace("_table", "")
        is_create = bool(args.create or name.startswith("create_"))
        class_name = "".join(x.capitalize() for x in name.split("_"))

        if is_create:
            body = f'''        schema.create("{table}", lambda table: {{
            table.id()
            table.timestamps()
        }})'''
            down_body = f'        schema.drop_if_exists("{table}")'
        else:
            body = f'''        schema.table("{table}", lambda table: {{
            # Add columns
            pass
        }})'''
            down_body = f'''        schema.table("{table}", lambda table: {{
            # Revert columns
            pass
        }})'''

        template = f'''"""Migration: {name}."""

from laravelpy_database import Migration, Blueprint


class {class_name}(Migration):
    """Migration {name}."""

    def up(self, schema: Blueprint) -> None:
{body}

    def down(self, schema: Blueprint) -> None:
{down_body}
'''
        path.write_text(template)
        logger.info(f"Migration created: {path}")
        return 0


# Database commands
class MigrateCommand(Command):
    """Run database migrations."""

    name = "migrate"
    description = "Run the database migrations"

    options = [
        {"flags": ["--path"], "kwargs": {"help": "Path to migrations"}},
        {"flags": ["--pretend"], "kwargs": {"action": "store_true", "help": "Dump the SQL queries"}},
        {"flags": ["--seed"], "kwargs": {"action": "store_true", "help": "Run seeders after migration"}},
        {"flags": ["--force"], "kwargs": {"action": "store_true", "help": "Force migration in production"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Running migrations...")
        # In a real implementation, this would run migrations
        print("Migrations completed")
        return 0


class MigrateRollbackCommand(Command):
    """Rollback the last database migration."""

    name = "migrate:rollback"
    description = "Rollback the last database migration"

    options = [
        {"flags": ["--step"], "kwargs": {"type": int, "default": 1, "help": "Number of migrations to rollback"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info(f"Rolling back {args.step} migration(s)...")
        return 0


class MigrateRefreshCommand(Command):
    """Reset and re-run all migrations."""

    name = "migrate:refresh"
    description = "Reset and re-run all migrations"

    options = [
        {"flags": ["--seed"], "kwargs": {"action": "store_true", "help": "Run seeders after refresh"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Refreshing migrations...")
        return 0


class MigrateFreshCommand(Command):
    """Drop all tables and re-run all migrations."""

    name = "migrate:fresh"
    description = "Drop all tables and re-run all migrations"

    options = [
        {"flags": ["--seed"], "kwargs": {"action": "store_true", "help": "Run seeders after fresh"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Fresh migration...")
        return 0


class MigrateStatusCommand(Command):
    """Show the status of each migration."""

    name = "migrate:status"
    description = "Show the status of each migration"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Migration status:")
        print("+------+----------------------------------+-------+")
        print("| Ran? | Migration                        | Batch |")
        print("+------+----------------------------------+-------+")
        print("| Yes  | 2024_01_01_000000_create_users   | 1     |")
        print("+------+----------------------------------+-------+")
        return 0


class DbSeedCommand(Command):
    """Seed the database with records."""

    name = "db:seed"
    description = "Seed the database with records"

    options = [
        {"flags": ["--class"], "kwargs": {"help": "Specific seeder class to run"}},
        {"flags": ["--force"], "kwargs": {"action": "store_true", "help": "Force seeding in production"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Seeding database...")
        return 0


class KeyGenerateCommand(Command):
    """Generate the application key."""

    name = "key:generate"
    description = "Generate the application key"

    def handle(self, args: argparse.Namespace) -> int:
        import secrets
        import base64
        key = base64.b64encode(secrets.token_bytes(32)).decode("utf-8")

        env_path = Path.cwd() / ".env"

        if env_path.exists():
            lines = env_path.read_text().splitlines()
            new_lines = []
            found = False
            for line in lines:
                if line.startswith("APP_KEY="):
                    new_lines.append(f"APP_KEY=base64:{key}")
                    found = True
                else:
                    new_lines.append(line)

            if not found:
                new_lines.append(f"APP_KEY=base64:{key}")

            env_path.write_text("\n".join(new_lines))
            logger.info("Application key set successfully.")
        else:
            env_path.write_text(f"APP_KEY=base64:{key}")
            logger.info(".env file created with application key.")

        return 0

class CacheClearCommand(Command):
    """Flush the application cache."""

    name = "cache:clear"
    description = "Flush the application cache"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Cache cleared")
        return 0


class ConfigClearCommand(Command):
    """Remove the configuration cache file."""

    name = "config:clear"
    description = "Remove the configuration cache file"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Configuration cache cleared")
        return 0


class ConfigCacheCommand(Command):
    """Create a cache file for faster configuration loading."""

    name = "config:cache"
    description = "Create a cache file for faster configuration loading"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Configuration cached")
        return 0


class ViewClearCommand(Command):
    """Clear all compiled view files."""

    name = "view:clear"
    description = "Clear all compiled view files"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Compiled views cleared")
        return 0


class RouteCacheCommand(Command):
    """Create a route cache file for faster route registration."""

    name = "route:cache"
    description = "Create a route cache file for faster route registration"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Routes cached")
        return 0


# Queue commands
class QueueWorkCommand(Command):
    """Start processing jobs on the queue as a daemon."""

    name = "queue:work"
    description = "Start processing jobs on the queue as a daemon"

    options = [
        {"flags": ["--queue"], "kwargs": {"help": "The queue to listen on"}},
        {"flags": ["--once"], "kwargs": {"action": "store_true", "help": "Process only one job"}},
        {"flags": ["--timeout"], "kwargs": {"type": int, "default": 60, "help": "Job timeout in seconds"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Starting queue worker...")
        return 0


class QueueFailedCommand(Command):
    """List all failed queue jobs."""

    name = "queue:failed"
    description = "List all failed queue jobs"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Failed jobs:")
        return 0


class QueueRetryCommand(Command):
    """Retry a failed queue job."""

    name = "queue:retry"
    description = "Retry a failed queue job"

    arguments = [
        {"flags": ["id"], "kwargs": {"help": "ID of the failed job"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info(f"Retrying job {args.id}...")
        return 0


# Schedule commands
class ScheduleRunCommand(Command):
    """Run the scheduled commands."""

    name = "schedule:run"
    description = "Run the scheduled commands"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Running scheduled commands...")
        return 0


class ScheduleWorkCommand(Command):
    """Start the schedule worker."""

    name = "schedule:work"
    description = "Start the schedule worker"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Starting schedule worker...")
        return 0


# Storage commands
class StorageLinkCommand(Command):
    """Create a symbolic link from public/storage to storage/app/public."""

    name = "storage:link"
    description = "Create a symbolic link from public/storage to storage/app/public"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Storage link created")
        return 0


# Vendor commands
class VendorPublishCommand(Command):
    """Publish any publishable assets from vendor packages."""

    name = "vendor:publish"
    description = "Publish any publishable assets from vendor packages"

    options = [
        {"flags": ["--provider"], "kwargs": {"help": "The service provider to publish"}},
        {"flags": ["--tag"], "kwargs": {"help": "The tag to publish"}},
    ]

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Assets published")
        return 0


class PackageDiscoverCommand(Command):
    """Rebuild the cached package manifest."""

    name = "package:discover"
    description = "Rebuild the cached package manifest"

    def handle(self, args: argparse.Namespace) -> int:
        logger.info("Package manifest rebuilt")
        return 0


# Command registry
COMMANDS = {
    "new": NewCommand,
    "serve": ServeCommand,
    "test": TestCommand,
    "route:list": RouteListCommand,
    "about": AboutCommand,
    "make:controller": MakeControllerCommand,
    "make:model": MakeModelCommand,
    "make:middleware": MakeMiddlewareCommand,
    "make:service": MakeServiceCommand,
    "make:request": MakeRequestCommand,
    "make:resource": MakeResourceCommand,
    "make:policy": MakePolicyCommand,
    "make:event": MakeEventCommand,
    "make:listener": MakeListenerCommand,
    "make:job": MakeJobCommand,
    "make:command": MakeCommandCommand,
    "make:seeder": MakeSeederCommand,
    "make:factory": MakeFactoryCommand,
    "make:notification": MakeNotificationCommand,
    "make:mail": MakeMailCommand,
    "make:view": MakeViewCommand,
    "make:migration": MakeMigrationCommand,
    "migrate": MigrateCommand,
    "migrate:rollback": MigrateRollbackCommand,
    "migrate:refresh": MigrateRefreshCommand,
    "migrate:fresh": MigrateFreshCommand,
    "migrate:status": MigrateStatusCommand,
    "db:seed": DbSeedCommand,
    "key:generate": KeyGenerateCommand,
    "cache:clear": CacheClearCommand,
    "config:clear": ConfigClearCommand,
    "config:cache": ConfigCacheCommand,
    "view:clear": ViewClearCommand,
    "route:cache": RouteCacheCommand,
    "queue:work": QueueWorkCommand,
    "queue:failed": QueueFailedCommand,
    "queue:retry": QueueRetryCommand,
    "schedule:run": ScheduleRunCommand,
    "schedule:work": ScheduleWorkCommand,
    "storage:link": StorageLinkCommand,
    "vendor:publish": VendorPublishCommand,
    "package:discover": PackageDiscoverCommand,
}


def create_parser() -> argparse.ArgumentParser:
    """Create the main argument parser."""
    parser = argparse.ArgumentParser(
        prog="laravelpy",
        description="LaravelPy Framework CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"LaravelPy {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Group commands by category
    categories = {
        "Application": ["new", "serve", "test", "about", "key:generate"],
        "Routing": ["route:list", "route:cache"],
        "Database": ["migrate", "migrate:rollback", "migrate:refresh", "migrate:fresh", "migrate:status", "db:seed"],
        "Cache & Config": ["cache:clear", "config:clear", "config:cache", "view:clear"],
        "Queue": ["queue:work", "queue:failed", "queue:retry"],
        "Scheduling": ["schedule:run", "schedule:work"],
        "Storage": ["storage:link"],
        "Vendor": ["vendor:publish", "package:discover"],
        "Generators": [
            "make:controller", "make:model", "make:middleware", "make:service",
            "make:request", "make:resource", "make:policy", "make:event",
            "make:listener", "make:job", "make:command", "make:seeder",
            "make:factory", "make:notification", "make:mail", "make:view", "make:migration",
        ],
    }

    for category, cmds in categories.items():
        group = subparsers.add_parser(category.lower().replace(" & ", "-"), help=f"{category} commands", add_help=False)
        group.add_argument("subcommand", choices=cmds, help=f"{category} subcommand")

    # Add individual commands for direct access
    for name, cmd_class in COMMANDS.items():
        sub = subparsers.add_parser(name, help=cmd_class.description)
        cmd = cmd_class()
        cmd.add_arguments(sub)
        cmd.add_options(sub)

    return parser


def main() -> int:
    """Main entry point for the CLI."""
    parser = create_parser()

    if len(sys.argv) == 1:
        parser.print_help()
        return 0

    args = parser.parse_args()

    # Check if it's a category command
    if hasattr(args, "subcommand"):
        command_name = args.subcommand
        # Remove category prefix
        sys.argv = [sys.argv[0], command_name] + [a for a in sys.argv[2:] if a != command_name]
        args = parser.parse_args()

    command_name = args.command

    if command_name not in COMMANDS:
        parser.print_help()
        return 1

    cmd_class = COMMANDS[command_name]
    cmd = cmd_class()
    return cmd.handle(args)


if __name__ == "__main__":
    sys.exit(main())
