# LaravelPy Architecture Document

## Overview

LaravelPy is a complete Python reimplementation of the Laravel 13 framework experience. This document describes the high-level architecture, design principles, and technical decisions.

## Design Principles

### 1. Laravel-First API Design
All public APIs mirror Laravel 13's documented behavior as closely as possible in Python. Developers familiar with Laravel should feel at home.

### 2. ASGI-First Architecture
Built on ASGI (Asynchronous Server Gateway Interface) for modern Python web applications. Optional WSGI adapter for legacy compatibility.

### 3. Explicit Over Implicit
Prefer explicit configuration and registration over magic. Use Python's type hints for clarity.

### 4. Modular Monorepo
Each major framework component is a separate package with well-defined boundaries. Users install only what they need.

### 5. Infrastructure Libraries as Implementation Details
Use SQLAlchemy, Alembic, Jinja2, Redis clients, etc. internally but expose Laravel-inspired APIs.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        laravelpy-core                           │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │ Application  │ │   Container  │ │    Kernel    │            │
│  │   (App)      │ │  (IoC/DI)    │ │  (HTTP/Console)          │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │   Config     │ │  Providers   │ │   Routing    │            │
│  │  Repository  │ │  (Lifecycle) │ │   Engine     │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │  Middleware  │ │  Exceptions  │ │   Logging    │            │
│  │  Pipeline    │ │  Handler     │ │   Manager    │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
└─────────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼───────────────────┐
          ▼                   ▼                   ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│ laravelpy-database│ │  laravelpy-auth  │ │ laravelpy-cache  │
│                  │ │                  │ │                  │
│ • Query Builder  │ │ • Guards         │ │ • Cache Manager  │
│ • Eloquent ORM   │ │ • Providers      │ │ • Stores         │
│ • Migrations     │ │ • Password Reset │ │ • Locks          │
│ • Seeders        │ │ • Email Verify   │ │                  │
└──────────────────┘ └──────────────────┘ └──────────────────┘
          │                   │                   │
          ▼                   ▼                   ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│ laravelpy-queue  │ │ laravelpy-mail   │ │laravelpy-filesys │
│                  │ │                  │ │                  │
│ • Job/Queue      │ │ • Transports     │ │ • Disks          │
│ • Workers        │ │ • Templates      │ │ • Upload/Download│
│ • Scheduling     │ │ • Attachments    │ │ • S3/Local       │
└──────────────────┘ └──────────────────┘ └──────────────────┘
```

## Core Components

### 1. Application (`laravelpy.core.application`)

The central `Application` class is the heart of the framework. It:
- Holds the service container
- Manages the application lifecycle (boot, handle request, terminate)
- Provides access to configuration, routing, and all services
- Implements the `Container` interface for direct service resolution

```python
# Usage
app = Application()
app.boot()
response = app.handle_request(request)
app.terminate()
```

### 2. Service Container (`laravelpy.core.container`)

The IoC container manages class dependencies and performs dependency injection.

Key features:
- **Bindings**: `bind()`, `singleton()`, `scoped()`, `instance()`
- **Resolution**: `make()`, `resolve()`, automatic constructor injection
- **Method Injection**: `call()` for arbitrary method invocation
- **Contextual Binding**: Different implementations per context
- **Tags and Aliases**: Group and reference bindings
- **Circular Dependency Detection**: Prevents infinite recursion
- **Deferred Providers**: Lazy-load providers on first resolution

```python
# Binding
container.bind(PaymentInterface, StripePayment)
container.singleton(Logger, FileLogger)

# Resolution
payment = container.make(PaymentInterface)
service = container.resolve(UserService)  # Auto-injects dependencies
```

### 3. HTTP Kernel (`laravelpy.core.http.kernel`)

The HTTP kernel handles the request lifecycle:
1. Bootstrap the application
2. Run global middleware
3. Match route
4. Run route middleware
5. Execute controller
6. Convert response
7. Run termination middleware

```python
class HttpKernel:
    def handle(self, request: Request) -> Response:
        # 1. Bootstrap
        self.app.bootstrap()
        
        # 2. Global middleware
        request = self.run_global_middleware(request)
        
        # 3. Route matching
        route = self.router.match(request)
        
        # 4. Route middleware
        request = self.run_route_middleware(request, route)
        
        # 5. Controller execution
        response = self.dispatch_to_controller(route, request)
        
        # 6. Response conversion
        response = self.prepare_response(response)
        
        # 7. Termination
        self.terminate(request, response)
        
        return response
```

### 4. Routing Engine (`laravelpy.core.routing`)

The router provides a fluent API for defining routes:

```python
# Basic routes
Route.get("/", HomeController.index)
Route.post("/users", UserController.store)

# Named routes
Route.get("/users/{id}", UserController.show).name("users.show")

# Route groups
Route.group(prefix="/admin", middleware=["auth"], routes=admin_routes)

# Resource routes
Route.resource("/users", UserController)

# API resources
Route.api_resource("/api/users", UserController)
```

Features:
- All HTTP methods (GET, POST, PUT, PATCH, DELETE, OPTIONS, HEAD, ANY, MATCH)
- Route parameters with constraints
- Named routes and URL generation
- Route groups with prefixes, middleware, name prefixes
- Subdomain routing
- Route model binding (implicit and explicit)
- Resource and API resource routes
- Route caching for production

### 5. Middleware Pipeline (`laravelpy.core.middleware`)

Middleware provides a mechanism for filtering HTTP requests:

```python
class AuthMiddleware:
    def handle(self, request: Request, next: Callable) -> Response:
        if not request.user:
            return redirect("login")
        return next(request)
```

Features:
- Global middleware (runs on every request)
- Route middleware (assigned to specific routes)
- Middleware groups (web, api)
- Middleware aliases for shorthand
- Priority ordering
- Parameters and exclusions

### 6. Configuration (`laravelpy.core.config`)

Configuration is loaded from Python files in `config/` directory and environment variables:

```python
# config/app.py
DEBUG = env("APP_DEBUG", False)
APP_URL = env("APP_URL", "http://localhost")

# Usage
config = app.config
debug = config.get("app.debug")
```

Features:
- Environment-based configuration via `.env`
- Configuration caching for production
- Type-safe access with defaults
- Nested configuration keys

### 7. Exception Handling (`laravelpy.core.exceptions`)

Centralized exception handling with customizable rendering:

```python
class ExceptionHandler:
    def render(self, request: Request, exception: Exception) -> Response:
        if isinstance(exception, ValidationException):
            return self.render_validation_error(request, exception)
        if isinstance(exception, HttpException):
            return self.render_http_error(request, exception)
        return self.render_generic_error(request, exception)
```

### 8. Logging (`laravelpy.core.logging`)

Structured logging with multiple channels:

```python
Log.channel("daily").info("User logged in", {"user_id": 1})
Log.error("Payment failed", {"order_id": 123, "error": str(e)})
```

## Optional Packages

### Database (`laravelpy.database`)

Built on SQLAlchemy 2.x with Laravel-inspired API:

```python
# Query Builder
users = DB.table("users").where("active", True).get()

# Eloquent ORM
user = User.where("email", "john@example.com").first()
user.posts().where("published", True).get()

# Relationships
class User(Model):
    def posts(self):
        return self.has_many(Post)
```

### Authentication (`laravelpy.auth`)

Multiple guard support with session and token authentication:

```python
# Login
Auth.attempt({"email": "john@example.com", "password": "secret"})

# Guards
Auth.guard("web").user()
Auth.guard("api").user()
```

### Cache (`laravelpy.cache`)

Multiple store support with tags and locks:

```python
Cache.put("key", "value", ttl=300)
Cache.remember("key", 300, lambda: expensive_computation())
Cache.lock("key", 10).block(5, lambda: critical_section())
```

### Queue (`laravelpy.queue`)

Background job processing with multiple backends:

```python
# Dispatch job
ProcessPodcast.dispatch(podcast)

# Queue worker
# laravelpy queue:work
```

### Scheduling (`laravelpy.scheduling`)

Fluent task scheduling:

```python
Schedule.command("reports:generate").daily()
Schedule.job(GenerateReport()).hourly().timezone("UTC")
```

## Application Structure

Generated applications follow Laravel conventions:

```
blog/
├── app/
│   ├── Console/
│   ├── Exceptions/
│   ├── Http/
│   │   ├── Controllers/
│   │   ├── Middleware/
│   │   ├── Requests/
│   │   └── Resources/
│   ├── Models/
│   ├── Providers/
│   ├── Services/
│   ├── Policies/
│   ├── Events/
│   ├── Listeners/
│   ├── Jobs/
│   ├── Notifications/
│   └── Mail/
├── bootstrap/
│   └── app.py
├── config/
├── database/
│   ├── factories/
│   ├── migrations/
│   └── seeders/
├── public/
├── resources/
│   ├── css/
│   ├── js/
│   └── views/
├── routes/
│   ├── web.py
│   ├── api.py
│   └── console.py
├── storage/
├── tests/
├── .env
├── artisan
└── pyproject.toml
```

## Request Lifecycle

```
1. Request enters ASGI server (uvicorn)
2. AsgiApplication.__call__(scope, receive, send)
3. Convert ASGI scope to Request object
4. Application.handle_request(request)
   a. Bootstrap application (if not booted)
   b. Run global middleware
   c. Match route
   d. Run route middleware
   e. Resolve controller from container
   f. Execute controller (with dependency injection)
   g. Convert return value to Response
   h. Run termination middleware
5. Convert Response to ASGI response
6. Send response via ASGI send()
```

## Service Provider Lifecycle

```
1. Application.register(provider)
2. provider.register() - Bind services to container
3. Application.boot() - Called after all providers registered
4. provider.boot() - Access other services, register routes, etc.
5. Request handling begins
6. Application.terminate() - Called on shutdown
7. provider.terminate() - Cleanup
```

## Database Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    laravelpy-database                       │
├─────────────────────────────────────────────────────────────┤
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐ │
│  │  Connection    │  │  Query Builder │  │    Schema      │ │
│  │  Manager       │  │   (Fluent)     │  │    Builder     │ │
│  └────────────────┘  └────────────────┘  └────────────────┘ │
│         │                   │                   │             │
│         ▼                   ▼                   ▼             │
│  ┌────────────────────────────────────────────────────────┐  │
│  │                    SQLAlchemy 2.x Core                  │  │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────────┐  │  │
│  │  │ MySQL   │ │PostgreSQL│ │ SQLite  │ │    Other    │  │  │
│  │  │ Dialect │ │ Dialect │ │ Dialect │ │  Dialects   │  │  │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
│         │                                                   │
│         ▼                                                   │
│  ┌────────────────────────────────────────────────────────┐  │
│  │                    Eloquent ORM Layer                    │  │
│  │  ┌────────┐ ┌──────────┐ ┌─────────┐ ┌──────────────┐  │  │
│  │  │ Model  │ │Relationships│ │ Scopes  │ │  Events/     │  │  │
│  │  │ Base   │ │            │ │         │ │  Observers   │  │  │
│  │  └────────┘ └──────────┘ └─────────┘ └──────────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
│         │                                                   │
│         ▼                                                   │
│  ┌────────────────────────────────────────────────────────┐  │
│  │                    Migrations (Alembic)                 │  │
│  │  ┌──────────┐ ┌─────────┐ ┌──────────┐ ┌────────────┐  │  │
│  │  │  Schema  │ │ Blueprint│ │  Migrator │ │  Seeder   │  │  │
│  │  │ Builder  │ │          │ │           │ │           │  │  │
│  │  └──────────┘ └─────────┘ └──────────┘ └────────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Async/Sync Execution Model

LaravelPy supports both synchronous and asynchronous code:

```python
# Sync controller
class UserController:
    def show(self, id: int):
        return User.find(id)

# Async controller
class UserController:
    async def show(self, id: int):
        return await User.find_async(id)
```

The framework uses an execution adapter to run sync code in a thread pool without blocking the event loop.

## Security Considerations

1. **CSRF Protection**: Built-in middleware with origin verification
2. **CORS**: Configurable cross-origin resource sharing
3. **Security Headers**: HSTS, CSP, X-Frame-Options, etc.
4. **SQL Injection Prevention**: Parameterized queries only
5. **Password Hashing**: Argon2id via passlib
6. **Session Security**: Secure, HttpOnly, SameSite cookies
7. **Encryption**: AES-256-GCM for application encryption
8. **Rate Limiting**: Configurable per-route and global

## Testing Strategy

- **Unit Tests**: Individual components in isolation
- **Feature Tests**: Full HTTP request/response cycles
- **Integration Tests**: Database, queue, cache, mail integration
- **Browser Tests**: Optional Playwright/Selenium integration
- **Contract Tests**: Package interface compliance

## Deployment

- **ASGI Server**: Uvicorn/Gunicorn with uvicorn workers
- **Process Manager**: systemd, supervisor, or Docker
- **Static Files**: Nginx/CDN for public assets
- **SSL/TLS**: Handled by reverse proxy
- **Health Checks**: `/health` endpoint for load balancers

## Extension Points

1. **Service Providers**: Register bindings, routes, commands
2. **Middleware**: Custom request/response processing
3. **Guards/Providers**: Custom authentication
4. **Cache Stores**: Custom cache backends
5. **Queue Drivers**: Custom queue backends
6. **Filesystem Drivers**: Custom storage backends
7. **Notification Channels**: Custom delivery channels
8. **Broadcast Drivers**: Custom real-time backends

## Versioning and Compatibility

- **Python**: 3.12+
- **Semantic Versioning**: MAJOR.MINOR.PATCH
- **LTS Releases**: Long-term support for major versions
- **Upgrade Guides**: Documented breaking changes

---

*This architecture document is a living document and will be updated as implementation progresses.*