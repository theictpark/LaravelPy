# LaravelPy

A complete Python reimplementation of the Laravel 13 framework experience.

## Overview

LaravelPy brings the elegant syntax and powerful features of Laravel to Python developers. It provides a full-featured web application framework with:

- **Core**: Application container, HTTP kernel, routing, middleware
- **Database**: Query builder, ORM (Eloquent-like), migrations
- **Authentication**: Guards, providers, password reset
- **Cache**: Multiple stores, locks, tags
- **Queue**: Job queues, workers, delayed jobs
- **Mail**: Multiple transports, notifications
- **Filesystem**: Storage abstraction, multiple disks
- **Notifications**: Multi-channel notifications
- **Broadcasting**: Real-time broadcasting
- **Scheduling**: Task scheduling
- **CLI**: Artisan-like command-line interface
- **Testing**: Comprehensive testing utilities

## Installation

```bash
# Install core framework
pip install -e packages/laravelpy-core

# Install CLI
pip install -e packages/laravelpy-cli

# Create a new LaravelPy application
laravelpy new myapp
cd myapp
laravelpy serve
```

## Package Structure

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

## Development

```bash
# Run tests
pytest packages/laravelpy-core/tests/

# Lint
ruff check packages/laravelpy-core/
ruff format --check packages/laravelpy-core/

# Type check
mypy packages/laravelpy-core/
```

## Documentation

- [Feature Parity Matrix](docs/laravel13-feature-parity.md)
- [Architecture](docs/architecture.md)
- [Implementation Roadmap](docs/implementation-roadmap.md)
- [Technical Decisions](docs/technical-decisions.md)

## License

MIT