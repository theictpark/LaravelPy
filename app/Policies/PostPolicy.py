"""Policy for PostPolicy."""

from laravelpy_auth import Policy
from app.Models.Post import Post


class PostPolicy(Policy):
    """PostPolicy policy."""

    def view(self, user, model: Post) -> bool:
        return True

    def create(self, user) -> bool:
        return True

    def update(self, user, model: Post) -> bool:
        return True

    def delete(self, user, model: Post) -> bool:
        return True
