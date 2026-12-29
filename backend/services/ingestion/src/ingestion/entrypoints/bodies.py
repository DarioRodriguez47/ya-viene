"""The batch as it arrives and the receipt that answers it."""

from typing import Any

from pydantic import BaseModel, Field, ValidationError
from pydantic_core import to_json
from yaviene_platform.contracts import PositionReported

MAX_BATCH = 500


class BatchBody(BaseModel):
    # Items stay unparsed so that a bad one does not reject its neighbours.
    positions: list[Any] = Field(min_length=1, max_length=MAX_BATCH)


class RejectionBody(BaseModel):
    index: int
    reason: str


class ReceiptBody(BaseModel):
    accepted: int
    rejected: list[RejectionBody]


def split_batch(items: list[Any]) -> tuple[list[PositionReported], list[RejectionBody]]:
    accepted: list[PositionReported] = []
    rejected: list[RejectionBody] = []
    for index, item in enumerate(items):
        try:
            # The contract is strict: only its JSON mode reads dates, UUIDs and enums.
            accepted.append(PositionReported.model_validate_json(to_json(item), by_name=False))
        except ValidationError as error:
            rejected.append(RejectionBody(index=index, reason=describe(error)))
    return accepted, rejected


def describe(error: ValidationError) -> str:
    return "; ".join(
        ": ".join(filter(None, [".".join(map(str, item["loc"])), item["msg"]]))
        for item in error.errors(include_url=False, include_input=False, include_context=False)
    )
