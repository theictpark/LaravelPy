# LaravelPy Technical Decisions

## Python Version and Ecosystem

### Python 3.12+
- Minimum Python version: 3.12
- Rationale: Modern type hints (TypeGuard, `str | None`, etc.), improved async support, security fixes
- Target: Python 3.12+ with optional 3.10 compatibility for broader adoption

### Dependency Management: Poetry
- Primary: `pyproject.toml` with `[project]`, `[tool.poetry.dependencies]`
- Optional extras for database, cache, auth, ai, etc.
- Lock file for reproducible builds

### Package Format
- Each package has its own `pyproject.toml`
- Root `pyproject.toml` defines the monorepo with `[project]`, `[tool.poetry.group.dev]`, etc.
- Packages can be installed individually: `pip install laravelpy-core`, `pip install laravelpy[mysql]`

## Core Infrastructure Decisions

### ASGI-First Architecture
- Primary entry point: ASGI application via `uvicorn`
- Optional WSGI adapter for legacy deployment
- Event loop never blocks: sync code runs in thread pool adapter
- Recommended server: Uvicorn with `--workers` for production

### Service Container (IoC)
- Python-inspired but Laravel-convention-aligned
- Uses type hints for automatic dependency resolution
- `bind()`, `singleton()`, `scoped()`, `instance()`, `make()`, `resolve()`
- Method injection via `call()`
- Circular dependency detection with clear error messages
- Tagging and aliasing for advanced use cases
- Deferred providers for lazy loading

**Implementation**: Custom container class (not PSR-11 compliant, but PSR-11 compatible wrapper available)

### Jinja2 as Template Engine
- Primary template engine: Jinja2 (standard Python choice)
- Laravel Blade compatibility layer via custom compiler (deferred to Phase 2+)
- Layout inheritance via Jinja2 `extends`/`block`
- Components via Jinja2 includes with data
- Template helpers and composers as first-class citizens

**Rationale**: Django uses its own template engine; Jinja2 is the Python standard with active maintenance and excellent feature set.

### SQLAlchemy 2.x as Database Engine
- Internal SQL expression infrastructure
- Not exposed directly; Laravel-inspired query builder and ORM API on top
- Supports MySQL, PostgreSQL, SQLite drivers
- Async support via `sqlalchemy.ext.asyncio`

**Rationale**: Django uses SQLAlchemy-compatible patterns; SQLAlchemy 2.x is the modern standard for Python database access.

### Alembic for Migrations
- Migration infrastructure built on Alembic
- LaravelPy migration API on top of Alembic commands
- Programmatic migration API for tests

**Rationale**: Django uses its own migration system; Alembic is the SQLAlchemy-standard migration tool.

### Pydantic for Schema Validation
- Optional: Used where Python type system is insufficient
- Primary validation: LaravelPy's own validation system (Module G)
- Pydantic models as an optional integration layer

**Rationale**: Pydantic provides excellent validation but adds a dependency; LaravelPy's own system provides full parity.

### Pytest as Test Framework
- Primary: `pytest` with `pytest-asyncio` for async tests
- HTTP testing: `httpx` TestClient
- Coverage: `pytest-cov`
- Linting: `ruff` integrated via pytest
- Type checking: `mypy` or `pyright` via CI

**Rationale**: Most Python projects use pytest; aligns with Laravel's PHPUnit but in Python idioms.

## Package Architecture Decisions

### Monorepo Structure
```
LaravelPy/
├── packages/
│   ├── laravelpy-core/       # Core: Application, Container, Kernel
│   ├── laravelpy-cli/        # Artisan CLI
│   ├── laravelpy-database/   # DB: Query Builder, ORM, Migrations
│   ├── laravelpy-auth/       # Authentication
│   ├── laravelpy-cache/      # Cache
│   ├── laravelpy-queue/      # Queues
│   ├── laravelpy-mail/       # Mail
│   ├── laravelpy-filesystem/ # Filesystem
│   ├── laravelpy-notifications/ # Notifications
│   ├── laravelpy-broadcasting/ # Broadcasting
│   ├── laravelpy-scheduling/ # Task Scheduling
│   ├── laravelpy-ai/         # AI SDK
│   ├── laravelpy-inertia/    # Inertia.js
│   └── laravelpy-testing/    # Testing helpers
├── skeleton/                 # Generated application skeleton
├── docs/                     # Documentation
├── examples/                 # Example applications
├── tests/                    # Framework tests
├── benchmarks/               # Performance benchmarks
└── scripts/                  # Utility scripts
```

### Package Boundaries and Dependencies
- **laravelpy-core**: Required by all packages. No optional integrations (no Vue, Redis, AI)
- **laravelpy-database**: Depends on SQLAlchemy; optional MySQL/Postgres/Redis extras
- **laravelpy-auth**: Depends on laravelpy-core + optional database
- **laravelpy-cache**: Depends on laravelpy-core; optional Redis extras
- **laravelpy-queue**: Depends on laravelpy-core + optional cache extras
- **laravelpy-mail**: Depends on laravelpy-core
- **laravelpy-filesystem**: Depends on laravelpy-core; optional S3 extras
- **laravelpy-notifications**: Depends on laravelpy-mail + optional queue
- **laravelpy-broadcasting**: Depends on laravelpy-core; optional Redis extras
- **laravelpy-scheduling**: Depends on laravelpy-core
- **laravelpy-ai**: Completely optional, depends on nothing core
- **laravelpy-inertia**: Optional, depends on nothing core
- **laravelpy-testing**: Testing helpers that depend on core packages

### Extras System
```toml
# Root pyproject.toml
[project.optional-dependencies]
mysql = ["sqlalchemy[asyncmy]"]
postgres = ["sqlalchemy[asyncpg]"]
redis = ["redis"]
ai = ["httpx"]
inertia = ["jinja2"]
```

Users install: `pip install laravelpy`, `pip install laravelpy[mysql,redis,ai]`

### Dependency Direction
- Core → optional packages (bottom-up)
- No circular imports between packages
- Each package defines its own public API
- Internal implementation details stay within package boundaries

## Coding Standards

### Ruff (Linting + Formatting)
- `ruff check` for linting
- `ruff format` for code formatting (isort + black combined)
- Pre-commit hook for pre-commit enforcement

### MyPy (Type Checking)
- `mypy --strict` for new code
- Allow `Any` in specific, documented cases
- Type hints on all public APIs
- Follow PEP 484 + PEP 585 style

### Black Formatting
- Code formatted with black (via ruff format)
- Line length: 88 characters (black default)

### Docstrings
- Google-style docstrings for public API
- Napoleon extension enabled in Ruff
- All public functions/classes documented

### Type Annotations
- All function parameters and return types annotated
- Use `typing_extensions` for Python 3.10 compatibility where needed
- `Optional[Type]` instead of `Type | None` for broader compatibility
- `Literal` for constrained values

### Naming Conventions
- **Modules**: lowercase with underscores (`laravelpy.core`)
- **Classes**: PascalCase (`Application`, `ServiceProvider`)
- **Functions/methods**: snake_case (`bind`, `make`, `resolve`)
- **Constants**: UPPER_SNAKE_CASE (`DEBUG`, `APP_URL`)
- **Route parameters**: `{param}` syntax
- **Configuration keys**: dot-notation strings (`"app.debug"`)

## Implementation Philosophy

### Explicit Over Implicit
```python
# Explicit (LaravelPy style)
container.bind(UserService, UserServiceImpl)
user_service = container.make(UserService)

# Avoid: Magic auto-resolution without clear intent
```

### Pythonic Laravel APIs
```python
# Laravel 13 PHP
Route::get('/users', [UserController::class, 'index'])

# LaravelPy Python
Route.get("/users", UserController.index)
```

### Async/Sync Dual Support
- All public APIs support both sync and async
- Internal execution adapter runs sync code in thread pool
- ASGI event loop never blocks
- Example:
```python
# Sync
result = User.find(1)

# Async
result = await User.find_async(1)
```

### Configuration by Convention
- `.env` file at project root
- `config/{name}.py` files for typed configuration
- Environment variable prefix: `LARAVELPY_` or `APP_`
- Sensible defaults for everything

### Error Handling
- Custom exceptions throughout (`HttpException`, `ValidationException`, etc.)
- Exception handler converts to appropriate HTTP responses
- 4xx/5xx responses with meaningful bodies
- JSON errors for API requests, HTML for browser requests

## Known Technical Constraints

### Python/Laravel Differences
1. **No native PHP-like namespaces**: Use Python packages/modules instead
2. **No global state by default**: Container is explicit, not global
3. **Async model**: Python's async is cooperative; use thread pool for blocking ops
4. **Metaclass limitations**: Some PHP patterns don't translate directly
5. **Import system**: Python's import system differs from PHP's class autoloading

### Mitigation Strategies
1. Python packages provide natural namespacing
2. Explicit container registration preferred; magic only where Laravel idioms translate
3. Thread pool adapter for DB calls, file I/O, etc.
4. Class-based approach with `__init_subclass__` for some metaprogramming
5. `importlib` + `importlib.resources` for resource loading

## Development Workflow

### Pre-commit Hooks
- `ruff check --fix`
- `ruff format`
- `mypy` on changed files
- Tests must pass

### Branch Naming
- `feature/xyz` for new features
- `bugfix/xyz` for bug fixes
- `hotfix/xyz` for production fixes
- `release/x.y` for release branches

### Commit Message Format
```
feat: add user authentication

- Add session guard with cookie signing
- Add login/logout controllers
- Add Auth facade

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>
```

### Pull Request Process
1. Feature branch with failing tests
2. Implement feature with tests
3. Run full test suite
4. Run lint and type check
5. Update documentation
6. Maintainer review and merge

---

*Technical decisions document - living document, updated as implementation progresses.*