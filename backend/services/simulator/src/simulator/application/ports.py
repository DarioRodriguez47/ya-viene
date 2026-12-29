import logging
from collections.abc import Sequence
from typing import Protocol

from simulator.domain.values import PositionReport


class DeliveryError(Exception):
    """The batch did not get in, but it may on a later attempt."""

    log_level = logging.WARNING

    def __init__(self, message: str, retry_after_seconds: float = 0.0) -> None:
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class DeviceKeyRejectedError(DeliveryError):
    """Only a person can fix this, so it has to stand out in the log."""

    log_level = logging.ERROR


class BatchRejectedError(Exception):
    """The batch itself is wrong: sending it again cannot help."""


class PositionSink(Protocol):
    async def send(self, reports: Sequence[PositionReport]) -> None:
        """Deliver one batch, or raise DeliveryError or BatchRejectedError."""
        ...
