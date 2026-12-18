"""Migration for users table."""

from laravelpy_database import Migration, Blueprint


class CreateUsersTable(Migration):
    """Create users table."""

    def up(self, schema: Blueprint) -> None:
        schema.create("users", lambda table: {
            table.id()
            table.string("name")
            table.text("description").nullable()
            table.integer("status").default(1)
            table.boolean("is_active").default(True)
            table.timestamps()
        })

    def down(self, schema: Blueprint) -> None:
        schema.drop_if_exists("users")
