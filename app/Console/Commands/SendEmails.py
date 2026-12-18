"""Console command for SendEmails."""

from laravelpy_cli import Command
from argparse import Namespace


class SendEmails(Command):
    """SendEmails command."""

    name = "sendemails"
    description = "Command description"

    arguments = [
        {"flags": ["name"], "kwargs": {"help": "Argument description"}},
    ]

    options = [
        {"flags": ["--option"], "kwargs": {"help": "Option description"}},
    ]

    def handle(self, args: Namespace) -> int:
        """Execute the command."""
        print("Command executed")
        return 0
