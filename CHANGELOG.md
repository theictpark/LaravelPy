# LaravelPy Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Phase 19: Documentation, Examples and Deployment
  - CONTRIBUTING.md
  - Installation documentation
  - Deployment documentation
  - Example applications (planned)

## [0.1.0] - 2024-12-18

### Added
- **Phase 1-2**: Monorepo, Package Architecture, Foundation
  - Service Container with bind/singleton/make/resolve
  - Application lifecycle (bootstrap, handle, terminate)
  - Configuration system with dot-notation
  - Boot/terminate callbacks
  - Exception handlers

- **Phase 3**: HTTP Kernel and Routing Engine
  - HTTP Kernel with middleware pipeline
  - Routing engine with all HTTP methods
  - Route parameters, groups, resources
  - Route model binding
  - Route caching

- **Phase 4**: Middleware, Security
  - CSRF/PreventRequestForgery protection
  - CORS configuration
  - Session/Token/Cookie authentication guards
  - Rate limiting
  - Security headers (HSTS, CSP, X-Frame-Options, etc.)
  - Gates and policies

- **Phase 5**: Controllers, MVC, Views
  - Base Controller with middleware and DI
  - Resource controllers
  - Jinja2 template engine
  - View composers and components

- **Phase 6**: Database, Query Builder, ORM
  - Query builder with all methods
  - Transaction management
  - Eloquent-inspired ORM
  - Relationships (hasOne, hasMany, belongsTo, etc.)
  - Eager loading, scopes, events

- **Phase 7**: Migrations, Seeders, Factories
  - Schema builder and Blueprint
  - Migration commands
  - Model factories with relationships
  - Pagination integration

- **Phase 8**: Validation and Form Requests
  - Form Request implementation
  - All Laravel-style validation rules
  - Nested validation with dot notation
  - Custom rules and messages

- **Phase 9**: Authentication, Authorization, Sessions
  - Multiple guards (session, token, cookie)
  - Password confirmation and reset
  - Email verification
  - Gates and policies
  - Session management

- **Phase 10**: Cache, Events, Queues
  - Cache manager with multiple stores
  - Event dispatcher with listeners/subscribers
  - Queue manager with workers
  - Job batches, chains, delayed jobs

- **Phase 11**: Mail, Notifications, Filesystem
  - SMTP mail transport (5 implementations)
  - Mailgun, SES, Postmark adapters
  - Custom notification channels (Slack, Webhook, SMS, Pusher, Discord)
  - Storage manager with Local/S3 adapters
  - File operations, metadata, temporary URLs

- **Phase 12**: Scheduler, HTTP Client, Collections
  - Task scheduling with cron expressions
  - HTTP client with all methods
  - Laravel-style Collection API
  - LazyCollection

- **Phase 13**: API Resources, JSON:API
  - JsonResource base class
  - ResourceCollection with pagination
  - JSON:API document format

- **Phase 14**: Broadcasting, Real-Time
  - Channel abstraction (public, private, presence)
  - BroadcastEvent with serialization
  - BroadcastManager and EventProvider

- **Phase 15**: Search, Vector Search
  - Search abstraction and engine adapters
  - Searchable trait
  - pgVectorEngine with cosine similarity

- **Phase 16**: Inertia.js Integration
  - InertiaResponse, Middleware, SharedPropsManager
  - Partial reloads, Redirect handling
  - Flash data, Asset versioning

- **Phase 17**: Artisan CLI and Generators
  - `laravelpy new blog` project generation
  - `laravelpy serve` development server
  - 16 generator commands (make:controller, make:model, etc.)
  - Database commands (migrate, seed, etc.)

- **Phase 18**: Testing Framework
  - TestClient with all HTTP methods
  - Response assertions (status, JSON, redirect)
  - Auth and database testing helpers

### Changed
- N/A (initial release)

### Deprecated
- N/A

### Removed
- N/A

### Fixed
- N/A

### Security
- N/A

---

## Release Notes Template

## [X.Y.Z] - YYYY-MM-DD

### Added
- New features

### Changed
- Changes in existing functionality

### Deprecated
- Soon-to-be removed features

### Removed
- Removed features

### Fixed
- Bug fixes

### Security
- Vulnerability fixes