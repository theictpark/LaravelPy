# Graph Report - graphify-out  (2026-12-16)

## Corpus Check
- 62 files · ~53,431 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 2401 nodes · 4053 edges · 210 communities (19 shown, 191 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 292 edges (avg confidence: 0.88)
- Token cost: 15,000 input · 2,500 output

## Community Hubs (Navigation)
- Community 0
- Community 1
- Community 2
- Community 3
- Community 4
- Community 5
- Community 6
- Community 7
- Community 8
- Community 9
- Community 10
- Community 12
- Community 13
- Community 14
- Community 15
- Community 16
- Community 17
- Community 18
- Community 19
- Community 21
- Community 22
- Community 24
- Community 25
- Community 26
- Community 27
- Community 28
- Community 29
- Community 30
- Community 31
- Community 32
- Community 33
- Community 34
- Community 35
- Community 36
- Community 37
- Community 38
- Community 39
- Community 40
- Community 41
- Community 42
- Community 43
- Community 44
- Community 45
- Community 47
- Community 48
- Community 49
- Community 50
- Community 51
- Community 52
- Community 53
- Community 54
- Community 57
- Community 58
- Community 60
- Community 63
- Community 64
- Community 65
- Community 66
- Community 67
- Community 68
- Community 69
- Community 70
- Community 71
- Community 72
- Community 74
- Community 75
- Community 76
- Community 77
- Community 80
- Community 81
- Community 83
- Community 84
- Community 85
- Community 86
- Community 88
- Community 89
- Community 92
- Community 93
- Community 97
- Community 98
- Community 102
- Community 103
- Community 106
- Community 108
- Community 115
- Community 121
- Community 122
- Community 123
- Community 124
- Community 125
- Community 126
- Community 127
- Community 128
- Community 136
- Community 137
- Community 207
- Community 208

## God Nodes (most connected - your core abstractions)
1. `QueryBuilder` - 130 edges
2. `Model` - 111 edges
3. `Blueprint` - 94 edges
4. `Column` - 86 edges
5. `Connection` - 56 edges
6. `Collection` - 47 edges
7. `Application` - 42 edges
8. `Grammar` - 42 edges
9. `TestQueryBuilder` - 37 edges
10. `SimpleFaker` - 36 edges

## Surprising Connections (you probably didn't know these)
- `Application` --uses--> `NotFoundHttpException`  [INFERRED]
  packages/laravelpy-core/laravelpy_core/application.py → packages/laravelpy-core/laravelpy_core/exceptions.py
- `Application` --uses--> `JsonResponse`  [INFERRED]
  packages/laravelpy-core/laravelpy_core/application.py → packages/laravelpy-core/laravelpy_core/responses.py
- `ViewFactory` --uses--> `Application`  [INFERRED]
  packages/laravelpy-core/laravelpy_core/view.py → packages/laravelpy-core/laravelpy_core/application.py
- `Controller` --uses--> `HttpException`  [INFERRED]
  packages/laravelpy-core/laravelpy_core/controller.py → packages/laravelpy-core/laravelpy_core/exceptions.py
- `Controller` --uses--> `ViewResponse`  [INFERRED]
  packages/laravelpy-core/laravelpy_core/controller.py → packages/laravelpy-core/laravelpy_core/view.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **** — file:decisions, decision:AsgiFirst, decision:SqlAlchemy, decision:Jinja2Engine, decision:PoetryMonorepo [INFERRED 1.00]
- **** — file:session_context, concept:CsrfProtection, concept:AuthGuards, concept:Controllers, concept:FormRequest, concept:ViewFactory [INFERRED 1.00]

## Communities (210 total, 191 thin omitted)

### Community 0 - "Community 0"
Cohesion: 0.05
Nodes (3): Grammar, MySqlGrammar, PostgresGrammar

### Community 1 - "Community 1"
Cohesion: 0.06
Nodes (12): any_route(), api_resource(), delete(), get(), head(), options(), patch(), post() (+4 more)

### Community 4 - "Community 4"
Cohesion: 0.06
Nodes (6): InMemoryStore, rate_limit(), decorator(), RateLimiter, RateLimiterInstance, RateLimitMiddleware

### Community 5 - "Community 5"
Cohesion: 0.07
Nodes (3): Binding, BindingScope, Container

### Community 6 - "Community 6"
Cohesion: 0.05
Nodes (10): AddQueuedCookiesToResponse, api_middleware(), BindingsMiddleware, EncryptCookiesMiddleware, register_middleware_groups(), ShareErrorsFromSession, StartSessionMiddleware, ThrottleRequestsMiddleware (+2 more)

### Community 12 - "Community 12"
Cohesion: 0.08
Nodes (5): BelongsTo, HasMany, HasOne, MorphOne, Relationship

### Community 19 - "Community 19"
Cohesion: 0.10
Nodes (6): BinaryResponse, DownloadResponse, ErrorResponse, RedirectResponse, Response, StreamedResponse

### Community 24 - "Community 24"
Cohesion: 0.08
Nodes (7): DateRule, ExistsRule, ImageRule, make_rule(), RequiredRule, StringRule, ValidationRule

### Community 27 - "Community 27"
Cohesion: 0.12
Nodes (8): AuthException, AuthorizationException, HttpException, MethodNotAllowedHttpException, NotAcceptableException, NotFoundHttpException, TooManyRequestsException, UnprocessableEntityException

### Community 29 - "Community 29"
Cohesion: 0.13
Nodes (5): auth_check(), auth_login(), auth_logout(), auth_user(), SessionGuard

### Community 30 - "Community 30"
Cohesion: 0.13
Nodes (3): cursor_paginate(), CursorPaginationResult, CursorPaginator

### Community 36 - "Community 36"
Cohesion: 0.13
Nodes (4): belongs_to(), has_many(), has_one(), morph_one()

### Community 40 - "Community 40"
Cohesion: 0.17
Nodes (5): create(), factory(), Factory, FactoryState, make()

### Community 45 - "Community 45"
Cohesion: 0.12
Nodes (4): FileRule, InRule, IntegerRule, UniqueRule

### Community 48 - "Community 48"
Cohesion: 0.16
Nodes (6): composer(), get_view_factory(), share(), view(), view_exists(), ViewResponse

### Community 49 - "Community 49"
Cohesion: 0.18
Nodes (4): allows(), authorize(), gate(), Policy

### Community 53 - "Community 53"
Cohesion: 0.15
Nodes (3): ValidationException, RequestSizeLimitsMiddleware, JsonResponse

### Community 57 - "Community 57"
Cohesion: 0.19
Nodes (3): paginate(), Paginator, simple_paginate()

### Community 69 - "Community 69"
Cohesion: 0.18
Nodes (13): laravelpy-auth, laravelpy-broadcasting, laravelpy-cache, laravelpy-cli, laravelpy-core, laravelpy-database, laravelpy-filesystem, laravelpy-inertia (+5 more)

## Knowledge Gaps
- **11 isolated node(s):** `laravelpy-ai`, `laravelpy-auth`, `laravelpy-broadcasting`, `laravelpy-cache`, `laravelpy-cli` (+6 more)
  These have ≤1 connection - possible missing edges. (Counts symbols only; 1101 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **191 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `QueryBuilder` connect `Community 14` to `Community 0`, `Community 132`, `Community 133`, `Community 7`, `Community 8`, `Community 9`, `Community 11`, `Community 12`, `Community 16`, `Community 21`, `Community 22`, `Community 23`, `Community 27`, `Community 28`, `Community 33`, `Community 36`, `Community 37`, `Community 46`, `Community 55`, `Community 61`, `Community 62`, `Community 68`, `Community 73`, `Community 81`, `Community 88`, `Community 94`, `Community 95`, `Community 99`, `Community 101`, `Community 103`, `Community 111`, `Community 112`, `Community 113`, `Community 114`?**
  _High betweenness centrality (0.221) - this node is a cross-community bridge._
- **Are the 11 inferred relationships involving `QueryBuilder` (e.g. with `Connection` and `Model`) actually correct?**
  _`QueryBuilder` has 11 INFERRED edges - model-reasoned connections that need verification._
- **What connects `laravelpy-ai`, `laravelpy-auth`, `laravelpy-broadcasting` to the rest of the system?**
  _11 weakly-connected nodes found - possible missing edges._
- **Should `Community 0` be split into smaller, more focused modules?**
  _Cohesion score 0.051923076923076926 - nodes in this community are weakly interconnected._
- **Why does `Model` connect `Community 16` to `Community 131`, `Community 132`, `Community 8`, `Community 9`, `Community 140`, `Community 12`, `Community 14`, `Community 20`, `Community 21`, `Community 22`, `Community 23`, `Community 27`, `Community 31`, `Community 36`, `Community 37`, `Community 46`, `Community 54`, `Community 71`, `Community 78`, `Community 81`, `Community 88`, `Community 100`, `Community 102`, `Community 103`, `Community 109`, `Community 110`, `Community 116`?**
  _High betweenness centrality (0.178) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `Model` (e.g. with `NotFoundHttpException` and `Connection`) actually correct?**
  _`Model` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Should `Community 1` be split into smaller, more focused modules?**
  _Cohesion score 0.05807622504537205 - nodes in this community are weakly interconnected._