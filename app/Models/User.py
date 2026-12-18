"""Model for User."""

from laravelpy_database import Model


class User(Model):
    """User model."""

    table = "users"
    fillable = ["name", "description", "status"]
    hidden = ["password", "remember_token"]
    casts = {
        "status": "integer",
        "is_active": "boolean",
    }
    timestamps = True
