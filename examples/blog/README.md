# LaravelPy Blog Example

A complete blog application demonstrating LaravelPy features.

## Features

- User authentication (registration, login, password reset)
- Post CRUD operations
- Categories and tags
- Comments system
- Search functionality
- API resources
- Background jobs (email notifications)
- Task scheduling (daily cleanup)
- Inertia.js frontend (optional)

## Quick Start

```bash
cd examples/blog
pip install -e .
cp .env.example .env
laravelpy migrate
laravelpy db:seed
laravelpy serve
```

Visit http://127.0.0.1:8000

## Project Structure

```
blog/
├── app/
│   ├── Http/
│   │   ├── Controllers/
│   │   │   ├── Auth/
│   │   │   │   ├── LoginController.py
│   │   │   │   ├── RegisterController.py
│   │   │   │   └── PasswordResetController.py
│   │   │   ├── PostController.py
│   │   │   ├── CategoryController.py
│   │   │   ├── CommentController.py
│   │   │   └── Api/
│   │   │       └── PostResource.py
│   │   ├── Middleware/
│   │   ├── Requests/
│   │   │   ├── StorePostRequest.py
│   │   │   └── StoreCommentRequest.py
│   │   └── Resources/
│   │       └── PostResource.py
│   ├── Models/
│   │   ├── User.py
│   │   ├── Post.py
│   │   ├── Category.py
│   │   ├── Tag.py
│   │   └── Comment.py
│   ├── Services/
│   │   └── PostService.py
│   ├── Policies/
│   │   └── PostPolicy.py
│   ├── Events/
│   │   └── PostCreated.py
│   ├── Listeners/
│   │   └── NotifySubscribers.py
│   ├── Jobs/
│   │   └── SendPostNotification.py
│   ├── Notifications/
│   │   └── NewPostNotification.py
│   └── Mail/
│       └── WelcomeMail.py
├── bootstrap/
│   └── app.py
├── config/
│   ├── app.py
│   ├── auth.py
│   ├── cache.py
│   ├── database.py
│   ├── mail.py
│   ├── queue.py
│   ├── session.py
│   └── view.py
├── database/
│   ├── migrations/
│   │   ├── create_users_table.py
│   │   ├── create_posts_table.py
│   │   ├── create_categories_table.py
│   │   ├── create_tags_table.py
│   │   ├── create_comments_table.py
│   │   └── create_post_tag_table.py
│   ├── seeders/
│   │   ├── DatabaseSeeder.py
│   │   ├── UserSeeder.py
│   │   ├── CategorySeeder.py
│   │   └── TagSeeder.py
│   └── factories/
│       ├── UserFactory.py
│       ├── PostFactory.py
│       └── CategoryFactory.py
├── resources/
│   ├── views/
│   │   ├── layouts/
│   │   │   └── app.html
│   │   ├── auth/
│   │   │   ├── login.html
│   │   │   └── register.html
│   │   ├── posts/
│   │   │   ├── index.html
│   │   │   ├── create.html
│   │   │   ├── edit.html
│   │   │   └── show.html
│   │   ├── components/
│   │   │   └── post-card.html
│   │   └── welcome.html
│   └── css/
│       └── app.css
├── routes/
│   ├── web.py
│   ├── api.py
│   └── console.py
├── storage/
├── tests/
│   ├── Feature/
│   │   ├── AuthTest.py
│   │   ├── PostTest.py
│   │   └── ApiTest.py
│   └── Unit/
├── .env.example
├── pyproject.toml
└── README.md
```

## Key Components

### Models

```python
# app/Models/Post.py
from laravelpy_database import Model

class Post(Model):
    table = "posts"
    fillable = ["title", "slug", "content", "excerpt", "user_id", "category_id", "published_at"]
    hidden = ["deleted_at"]
    casts = {
        "published_at": "datetime",
        "is_published": "boolean",
    }

    def user(self):
        return self.belongs_to(User)

    def category(self):
        return self.belongs_to(Category)

    def tags(self):
        return self.belongs_to_many(Tag)

    def comments(self):
        return self.has_many(Comment)
```

### Controller with Form Request

```python
# app/Http/Controllers/PostController.py
from laravelpy_core import Controller
from laravelpy_core import Request, Response
from app.Http.Requests.StorePostRequest import StorePostRequest
from app.Models.Post import Post
from app.Jobs.SendPostNotification import SendPostNotification

class PostController(Controller):
    def index(self, request: Request) -> Response:
        posts = Post.where("is_published", True).with_("user", "category", "tags").paginate(10)
        return Response.view("posts.index", {"posts": posts})

    def store(self, request: StorePostRequest) -> Response:
        post = Post.create(request.validated())
        SendPostNotification.dispatch(post)
        return Response.redirect(route("posts.show", post.id))

    def show(self, request: Request, id: int) -> Response:
        post = Post.with_("user", "category", "tags", "comments.user").find_or_fail(id)
        return Response.view("posts.show", {"post": post})
```

### Form Request Validation

```python
# app/Http/Requests/StorePostRequest.py
from laravelpy_core import FormRequest

class StorePostRequest(FormRequest):
    def authorize(self) -> bool:
        return self.user() is not None

    def rules(self) -> dict:
        return {
            "title": "required|string|max:255|unique:posts,title",
            "content": "required|string|min:100",
            "excerpt": "nullable|string|max:500",
            "category_id": "required|exists:categories,id",
            "tags": "nullable|array",
            "tags.*": "exists:tags,id",
            "published_at": "nullable|date",
        }
```

### Job for Background Processing

```python
# app/Jobs/SendPostNotification.py
from laravelpy_queue import Job
from dataclasses import dataclass
from app.Models.Post import Post

@dataclass
class SendPostNotification(Job):
    post: Post

    def handle(self) -> None:
        # Send notification to subscribers
        subscribers = User.where("subscribed", True).get()
        for user in subscribers:
            user.notify(NewPostNotification(self.post))
```

### API Resource

```python
# app/Http/Resources/PostResource.py
from laravelpy_api_resources import JsonResource

class PostResource(JsonResource):
    def to_array(self, request) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "slug": self.slug,
            "excerpt": self.excerpt,
            "content": self.content,
            "published_at": self.published_at,
            "user": {
                "id": self.user.id,
                "name": self.user.name,
            } if self.user else None,
            "category": {
                "id": self.category.id,
                "name": self.category.name,
            } if self.category else None,
            "tags": [{"id": t.id, "name": t.name} for t in self.tags],
        }
```

### Scheduling

```python
# routes/console.py
from laravelpy_scheduling import Schedule

Schedule.command("posts:cleanup").daily().at("02:00")
Schedule.job(CleanupOldPostsJob()).hourly()
```

## Running Tests

```bash
# All tests
laravelpy test

# Specific test
laravelpy test --filter=PostTest

# With coverage
laravelpy test --coverage
```

## Deployment

See [Deployment Guide](../deployment.md) for production deployment instructions.

## License

MIT License - see LICENSE file for details.