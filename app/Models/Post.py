"""Model for Post."""

from laravelpy_database import Model


class Post(Model):
    """Post model."""

    table = "posts"
    fillable = ["name", "description", "status"]
    hidden = ["password", "remember_token"]
    casts = {
        "status": "integer",
        "is_active": "boolean",
    }
    timestamps = True
