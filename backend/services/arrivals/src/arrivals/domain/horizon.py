from datetime import timedelta
from enum import Enum


class Horizon(Enum):
    """How far ahead a prediction was made."""

    NEAR = ("0-3", timedelta(minutes=3))
    MID = ("3-10", timedelta(minutes=10))
    FAR = ("10-30", timedelta(minutes=30))

    def __init__(self, label: str, limit: timedelta) -> None:
        self.label = label
        self.limit = limit

    @classmethod
    def of(cls, ahead: timedelta) -> "Horizon | None":
        """None beyond the last bucket: those predictions are not measured."""
        return next((horizon for horizon in cls if ahead <= horizon.limit), None)
