from datetime import datetime, timedelta
from typing import Protocol

SILENCE_LIMIT = timedelta(seconds=60)


class VehicleFact(Protocol):
    @property
    def vehicle_id(self) -> str: ...

    @property
    def observed_at(self) -> datetime: ...


def is_expired(fact: VehicleFact, now: datetime) -> bool:
    return now - fact.observed_at >= SILENCE_LIMIT


class FreshestByVehicle[Fact: VehicleFact]:
    """The newest fact of each vehicle, for as long as it is not expired."""

    def __init__(self) -> None:
        self._facts: dict[str, Fact] = {}

    def keep(self, fact: Fact, now: datetime) -> bool:
        """True when the fact changed what is known."""
        known = self._facts.get(fact.vehicle_id)
        outdated = known is not None and fact.observed_at <= known.observed_at
        if outdated or is_expired(fact, now):
            return False
        self._facts[fact.vehicle_id] = fact
        return True

    def get(self, vehicle_id: str, now: datetime) -> Fact | None:
        fact = self._facts.get(vehicle_id)
        if fact is None or is_expired(fact, now):
            return None
        return fact

    def current(self, now: datetime) -> tuple[Fact, ...]:
        return tuple(fact for fact in self._facts.values() if not is_expired(fact, now))

    def __len__(self) -> int:
        """Counts expired facts too, until they are dropped."""
        return len(self._facts)

    def drop_expired(self, now: datetime) -> tuple[str, ...]:
        """Forgets expired facts and names their vehicles."""
        gone = tuple(key for key, fact in self._facts.items() if is_expired(fact, now))
        for key in gone:
            del self._facts[key]
        return gone
