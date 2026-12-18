"""Job for ProcessPaymentJob."""

from laravelpy_queue import Job
from dataclasses import dataclass


@dataclass
class ProcessPaymentJob(Job):
    """ProcessPaymentJob job."""

    # data: str = ""

    def handle(self) -> None:
        """Execute the job."""
        pass
