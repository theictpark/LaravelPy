# Contributing to LaravelPy

Thank you for your interest in contributing to LaravelPy! This document provides guidelines for contributing to the project.

## Code of Conduct

By participating in this project, you agree to abide by our Code of Conduct. Please be respectful and constructive in all interactions.

## Getting Started

### Prerequisites

- Python 3.12+
- Git
- Poetry (recommended) or pip

### Development Setup

```bash
# Clone the repository
git clone https://github.com/laravelpy/laravelpy.git
cd laravelpy

# Install development dependencies
pip install -e "packages/laravelpy-core[dev]"
pip install -e "packages/laravelpy-cli[dev]"
# ... install other packages as needed

# Or install all packages
for pkg in packages/*; do
    pip install -e "$pkg[dev]"
done

# Run tests
pytest packages/laravelpy-core/tests/
pytest packages/laravelpy-database/tests/
# ... etc
```

## Development Workflow

### 1. Create a Feature Branch

```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes

- Follow the coding standards (see below)
- Write tests for new functionality
- Update documentation as needed

### 3. Run Tests

```bash
# Run all tests
pytest

# Run specific package tests
pytest packages/laravelpy-core/tests/ -v

# Run with coverage
pytest --cov=laravelpy_core packages/laravelpy-core/tests/
```

### 4. Run Linting and Type Checking

```bash
# Lint with ruff
ruff check packages/laravelpy-core/
ruff format --check packages/laravelpy-core/

# Type check with mypy
mypy packages/laravelpy-core/
```

### 5. Commit Changes

Follow conventional commit format:

```bash
git commit -m "feat: add new feature

- Detail 1
- Detail 2

Co-Authored-By: Your Name <email@example.com>"
```

### 6. Push and Create PR

```bash
git push origin feature/your-feature-name
# Create PR on GitHub
```

## Coding Standards

### Python Style

- **Formatter**: Ruff (compatible with Black)
- **Line Length**: 88 characters
- **Quotes**: Double quotes for strings
- **Imports**: Sorted with isort (built into Ruff)

### Type Hints

- All public functions/methods must have type hints
- Use `from __future__ import annotations` for forward references
- Prefer `list[str]` over `List[str]` (Python 3.9+)

### Docstrings

Use Google-style docstrings with Napoleon:

```python
def process_payment(amount: float, currency: str = "USD") -> PaymentResult:
    """Process a payment.

    Args:
        amount: The payment amount.
        currency: The currency code (default: USD).

    Returns:
        PaymentResult with status and transaction ID.

    Raises:
        PaymentError: If payment processing fails.
    """
    ...
```

### Naming Conventions

- **Classes**: PascalCase (`UserController`)
- **Functions/Methods**: snake_case (`process_payment`)
- **Constants**: UPPER_SNAKE_CASE (`MAX_RETRIES`)
- **Private**: Prefix with underscore (`_internal_method`)
- **Packages**: kebab-case (`laravelpy-core`)

## Testing Requirements

### Test Categories

1. **Unit Tests**: Test individual components in isolation
2. **Feature Tests**: Test full HTTP request/response cycles
3. **Integration Tests**: Test with real database, queue, cache, etc.

### Test Structure

```
tests/
├── unit/
│   ├── test_container.py
│   └── test_routing.py
├── feature/
│   ├── test_auth.py
│   └── test_routing.py
└── integration/
    ├── test_database.py
    └── test_queue.py
```

### Test Naming

```python
def test_user_can_login_with_valid_credentials():
    """Test that user can login with valid credentials."""
    ...

def test_user_cannot_login_with_invalid_password():
    """Test that user cannot login with invalid password."""
    ...
```

## Package Development

### Adding a New Package

1. Create directory: `packages/laravelpy-newpackage/`
2. Create `pyproject.toml` with proper metadata
3. Implement package in `laravelpy_newpackage/`
4. Add tests in `tests/`
5. Register in root `pyproject.toml` if needed

### Package Dependencies

- Core packages: Only depend on `laravelpy-core`
- Optional packages: Declare as optional dependencies
- Avoid circular dependencies

## Documentation

### Where to Document

- **API Documentation**: Docstrings in code
- **User Guides**: `docs/guides/` (to be created)
- **Architecture**: `docs/architecture.md`
- **Roadmap**: `docs/implementation-roadmap.md`

### Documentation Style

- Clear, concise explanations
- Code examples for all features
- Links to related documentation

## Reporting Issues

### Bug Reports

Include:
- LaravelPy version
- Python version
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Minimal code example

### Feature Requests

Include:
- Use case description
- Proposed API
- Benefits to users
- Potential implementation approach

## Pull Request Guidelines

### PR Title

Use conventional commits format:
- `feat: add new feature`
- `fix: resolve bug in X`
- `docs: update documentation for Y`
- `refactor: improve Z performance`
- `test: add tests for A`

### PR Description

```markdown
## Summary
Brief description of changes.

## Changes
- Change 1
- Change 2

## Testing
- Added unit tests for X
- Verified integration tests pass

## Documentation
- Updated docstrings
- Updated user guide (if applicable)
```

### Review Process

1. Automated checks must pass (tests, lint, type check)
2. At least one maintainer review required
3. Address review comments
4. Squash and merge

## Release Process

1. Update version in `pyproject.toml` files
2. Update `CHANGELOG.md`
3. Create release tag
4. Publish to PyPI (automated via CI)

## Getting Help

- **Discord**: [LaravelPy Community]
- **GitHub Discussions**: For questions and ideas
- **GitHub Issues**: For bugs and feature requests

---

Thank you for contributing to LaravelPy!