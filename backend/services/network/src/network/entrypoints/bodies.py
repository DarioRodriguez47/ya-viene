"""Response bodies of the values the platform does not already describe on the wire."""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from yaviene_platform.contracts import Direction
from yaviene_platform.network import Stop


class _Body(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True, from_attributes=True)


class LineSummaryBody(_Body):
    id: str
    code: str
    name: str
    system: str
    south_terminal: str
    north_terminal: str


class NearbyStopBody(_Body):
    stop: Stop
    line_id: str
    direction: Direction
    distance_meters: float
