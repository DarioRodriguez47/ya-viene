"""The committed network built from OpenStreetMap (data/network.json)."""

from pathlib import Path

from pydantic import BaseModel
from yaviene_platform.network import Line


class _NetworkFile(BaseModel):
    lines: tuple[Line, ...]


def read_lines(path: Path) -> tuple[Line, ...]:
    return _NetworkFile.model_validate_json(path.read_bytes()).lines
