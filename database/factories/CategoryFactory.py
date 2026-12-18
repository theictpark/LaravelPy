"""Factory for CategoryFactory."""

from laravelpy_database import Factory
from app.Models.Category import Category


class CategoryFactory(Factory):
    """CategoryFactory factory."""

    model = Category

    def definition(self) -> dict:
        return {
            # "field": self.faker.word(),
        }
