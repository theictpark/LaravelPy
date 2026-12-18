# LaravelPy Agents Documentation

## Project Overview
LaravelPy is a complete Python reimplementation of the Laravel 13 framework experience. This document provides guidance for agents working on the project.

## Current Phase
**Phase 0: Research and Planning** - Complete. Feature parity matrix, architecture document, implementation roadmap, and technical decisions created.

## How to Contribute

### Starting Work
1. Check the feature parity matrix (`docs/laravel13-feature-parity.md`) for what needs implementing
2. Review the implementation roadmap (`docs/implementation-roadmap.md`) for the current phase
3. Review technical decisions (`docs/technical-decisions.md`) for architectural constraints

### Development Commands
```bash
# Install the framework in development mode
pip install -e packages/laravelpy-core
pip install -e packages/laravelpy-cli

# Create a new LaravelPy application
laravelpy new blog

# Start the development server
cd blog
laravelpy serve

# Run the test suite
laravelpy test

# List registered routes
laravelpy route:list

# About info
laravelpy about
```

### Package Structure
Each package lives in `packages/` and has its own `pyproject.toml`:

| Package | Responsibility |
|---|---|
| `laravelpy-core` | Application, Container, Kernel - REQUIRED by all |
| `laravelpy-cli` | Artisan CLI command `laravelpy` |
| `laravelpy-database` | Query Builder, ORM, Migrations |
| `laravelpy-auth` | Authentication guards, providers |
| `laravelpy-cache` | Cache manager, stores, locks |
| `laravelpy-queue` | Queue manager, workers, jobs |
| `laravelpy-mail` | Mail transports, notifications |
| `laravelpy-filesystem` | Storage manager, disks |
| `laravelpy-notifications` | Notification channels |
| `laravelpy-broadcasting` | Broadcasting, channels |
| `laravelpy-scheduling` | Task scheduling |
| `laravelpy-ai` | AI SDK (optional) |
| `laravelpy-inertia` | Inertia.js integration (optional) |
| `laravelpy-testing` | Testing helpers |

### Adding a New Package
1. Create directory: `packages/laravelpy-<name>/`
2. Create `pyproject.toml` with appropriate dependencies
3. Implement the public API
4. Add tests in `tests/`
5. Register in root `pyproject.toml` `[tool.poetry.dependencies]` or `[tool.poetry.group.dev.dependencies]`

### Coding Standards
- **Ruff**: `ruff check`, `ruff format`
- **MyPy**: `mypy --strict` on public APIs
- **Docstrings**: Google style with Napoleon
- **Type hints**: All public functions/methods annotated
- **Naming**: snake_case for functions, PascalCase for classes
- **Line length**: 88 characters (black/ruff format)

### Test Requirements
- Every public API must have automated tests
- Test categories: unit, feature, integration, database, HTTP, auth, middleware, CLI
- SQLite testing by default; MySQL/PostgreSQL for integration
- Test isolation: fresh application per test class
- Sync and async test support

### Branch and Commit Workflow
```bash
# Create feature branch
git checkout -b feature/xyz

# Make changes, add tests
# Run tests
pytest packages/laravelpy-core/tests/

# Run lint
ruff check packages/laravelpy-core/
ruff format --check packages/laravelpy-core/

# Type check
mypy packages/laravelpy-core/

# Commit with conventional commits
git commit -m "feat: add xyz feature

- detail 1
- detail 2

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

### Getting Unstuck
1. Check `docs/laravel13-feature-parity.md` for the feature's current status
2. Check `docs/technical-decisions.md` for constraints
3. Review similar implemented features in other packages
4. Ask the user or check GitHub issues

### When to Ask for Help
- Blocked on a Python/Laravel translation issue
- Unclear how to implement a Laravel feature in Python
- Test failures you cannot resolve
- Performance concerns needing benchmark data
- Architecture questions about package boundaries

### Useful Links (to be filled as project progresses)
- Repository: [GitHub URL]
- Feature parity: `docs/laravel13-feature-parity.md`
- Architecture: `docs/architecture.md`
- Roadmap: `docs/implementation-roadmap.md`
- Technical decisions: `docs/technical-decisions.md`