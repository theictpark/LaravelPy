# LaravelPy Installation Guide

## Requirements

- **Python**: 3.12 or higher
- **Operating System**: Linux, macOS, or Windows
- **Database**: SQLite (default), MySQL 8.0+, PostgreSQL 14+
- **Optional**: Redis for caching, queues, broadcasting

## Quick Start

### 1. Install LaravelPy CLI

```bash
pip install laravelpy-cli
```

### 2. Create a New Project

```bash
laravelpy new blog
cd blog
```

This creates a complete LaravelPy application structure:
```
blog/
├── app/
│   ├── Console/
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
├── .env.example
├── pyproject.toml
└── README.md
```

### 3. Install Dependencies

```bash
pip install -e .
```

Or install with specific features:
```bash
# With database support
pip install -e ".[database]"

# With all optional features
pip install -e ".[database,redis,mail,queue,scheduler]"
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings
```

### 5. Run Migrations

```bash
laravelpy migrate
```

### 6. Start Development Server

```bash
laravelpy serve
```

Visit `http://127.0.0.1:8000` to see your application.

## Detailed Installation

### Using Poetry (Recommended)

```bash
# Install Poetry if not installed
curl -sSL https://install.python-poetry.org | python3 -

# Create new project with Poetry
poetry new my-project
cd my-project

# Add LaravelPy core
poetry add laravelpy-core

# Add optional packages
poetry add laravelpy-database laravelpy-auth laravelpy-cache
poetry add laravelpy-mail laravelpy-queue laravelpy-filesystem
```

### Using pip

```bash
# Core framework only
pip install laravelpy-core

# With database
pip install laravelpy-core laravelpy-database

# With all features
pip install laravelpy-core laravelpy-database laravelpy-auth \
    laravelpy-cache laravelpy-queue laravelpy-mail \
    laravelpy-notifications laravelpy-filesystem \
    laravelpy-broadcasting laravelpy-scheduling \
    laravelpy-http-client laravelpy-collections \
    laravelpy-api-resources laravelpy-search \
    laravelpy-inertia laravelpy-testing
```

### From Source

```bash
git clone https://github.com/laravelpy/laravelpy.git
cd laravelpy

# Install in development mode
for pkg in packages/*; do
    pip install -e "$pkg"
done
```

## Configuration

### Environment Variables

Key variables in `.env`:

```env
# Application
APP_NAME=LaravelPy
APP_ENV=local
APP_KEY=base64:your-app-key-here
APP_DEBUG=true
APP_URL=http://localhost:8000

# Database
DB_CONNECTION=sqlite
DB_DATABASE=database.sqlite

# Cache
CACHE_DRIVER=file

# Session
SESSION_DRIVER=file
SESSION_LIFETIME=120

# Queue
QUEUE_CONNECTION=sync

# Mail
MAIL_MAILER=smtp
MAIL_HOST=mailpit
MAIL_PORT=1025

# Broadcasting
BROADCAST_DRIVER=log
```

### Generating Application Key

```bash
# Auto-generated on project creation
# Or manually:
python -c "import secrets; print('base64:' + secrets.token_urlsafe(32))"
```

## Optional Dependencies

### Database Drivers

```bash
# PostgreSQL
pip install psycopg2-binary

# MySQL
pip install pymysql

# SQL Server
pip install pyodbc
```

### Redis

```bash
pip install redis
```

### Mail Providers

```bash
# Mailgun
pip install requests

# AWS SES
pip install boto3

# Postmark
pip install postmarker
```

### S3-Compatible Storage

```bash
pip install boto3
```

## Development Tools

```bash
# Code formatting
pip install ruff

# Type checking
pip install mypy

# Testing
pip install pytest pytest-asyncio pytest-cov

# Pre-commit hooks
pip install pre-commit
pre-commit install
```

## Verification

### Check Installation

```bash
laravelpy about
```

Should display:
```
LaravelPy Framework
========================================
Version: 0.1.0
Python: 3.12.x
Core Package: laravelpy-core

Installed Packages:
  - laravelpy-core
  - laravelpy-database
  - laravelpy-auth
  ...
```

### Run Tests

```bash
laravelpy test
```

### List Routes

```bash
laravelpy route:list
```

## Troubleshooting

### Common Issues

**ImportError: No module named 'laravelpy_core'**
```bash
# Ensure package is installed
pip install -e .
# Or
pip install laravelpy-core
```

**Database connection failed**
```bash
# Check .env configuration
# Ensure database file exists for SQLite
touch database.sqlite
```

**Permission denied on storage**
```bash
chmod -R 775 storage/
chmod -R 775 bootstrap/cache/
```

### Getting Help

- **Documentation**: [docs.laravelpy.dev]
- **GitHub Issues**: [github.com/laravelpy/laravelpy/issues]
- **Discord**: [discord.gg/laravelpy]