"""Create notifications. Callers own the transaction."""
from collections.abc import Iterable

from .. import models


def notify(recipients: Iterable[int], actor: int, message: str) -> None:
    """Notify every recipient except the person who acted."""
    for user in set(recipients) - {actor}:
        models.create_notification(user, message)
