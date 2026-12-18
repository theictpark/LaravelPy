"""Seeder for User."""

from laravelpy_database import Seeder
from app.Models.User import User


class UserSeeder(Seeder):
    """User seeder."""

    def run(self) -> None:
        User.factory().count(10).create()
