"""Factory for User."""

from laravelpy_database import Factory
from app.Models.User import User


class UserFactory(Factory):
    """User factory."""

    model = User

    def definition(self) -> dict:
        return {
            "name": self.faker.name(),
            "description": self.faker.text(),
            "status": 1,
            "is_active": True,
        }
