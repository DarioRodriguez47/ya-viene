"""The transport network as served by the network service (contracts/openapi/network.yaml)."""

from dataclasses import dataclass

from pydantic import ConfigDict
from pydantic.alias_generators import to_camel

from yaviene_platform.contracts import Direction

_WIRE = ConfigDict(alias_generator=to_camel, validate_by_name=True)


@dataclass(frozen=True)
class Stop:
    __pydantic_config__ = _WIRE

    id: str
    name: str
    latitude: float
    longitude: float
    progress_meters: float


@dataclass(frozen=True)
class LineDirection:
    __pydantic_config__ = _WIRE

    direction: Direction
    length_meters: float
    path: tuple[tuple[float, float], ...]
    """Ordered (longitude, latitude) pairs."""
    stops: tuple[Stop, ...]


@dataclass(frozen=True)
class Line:
    __pydantic_config__ = _WIRE

    id: str
    code: str
    name: str
    system: str
    south_terminal: str
    north_terminal: str
    directions: tuple[LineDirection, ...]
