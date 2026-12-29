import json
from collections.abc import AsyncIterator

import pytest
from yaviene_platform import dead_letters
from yaviene_platform.contracts import Channel
from yaviene_platform.dead_letters import DeadLetter, replay
from yaviene_platform.partitions import partition_of, stream_name

CHANNEL = Channel.POSITIONS_REPORTED


class InMemory:
    def __init__(self, *letters: DeadLetter) -> None:
        self.letters = list(letters)
        self.moved: list[tuple[str, str]] = []

    async def entries(self) -> AsyncIterator[DeadLetter]:
        for letter in list(self.letters):
            yield letter

    async def move(self, letter: DeadLetter, stream: str) -> None:
        self.letters.remove(letter)
        self.moved.append((letter.id, stream))


def letter(entry_id: str, event: str) -> DeadLetter:
    # The recorded partition is deliberately wrong: the vehicle decides, not the history.
    return DeadLetter(entry_id, "99", "old reason", event.encode())


async def test_sends_each_event_to_the_partition_of_its_vehicle(position_event) -> None:
    vehicles = ["BUS-001", "BUS-002"]
    letters = InMemory(*(letter(v, position_event(v).to_json()) for v in vehicles))

    result = await replay(letters, CHANNEL)

    assert (result.sent, result.kept) == (2, ())
    assert letters.moved == [(v, stream_name(CHANNEL, partition_of(v))) for v in vehicles]


async def test_keeps_and_reports_what_still_breaks_the_contract(position_event) -> None:
    wrong_latitude = json.loads(position_event().to_json())
    wrong_latitude["data"]["latitude"] = 200
    letters = InMemory(
        letter("1-0", "{not json"),
        letter("2-0", json.dumps(wrong_latitude)),
        letter("3-0", ""),
        letter("4-0", position_event().to_json()),
    )

    result = await replay(letters, CHANNEL)

    assert result.sent == 1
    assert [kept.id for kept in result.kept] == ["1-0", "2-0", "3-0"]
    assert result.kept[1].error.startswith("data.latitude: ")
    assert [left.id for left in letters.letters] == ["1-0", "2-0", "3-0"]


def test_an_event_that_is_not_text_can_still_be_listed() -> None:
    shown = json.loads(DeadLetter("1-0", "3", "why", b"\xff{").to_json())

    assert shown == {"id": "1-0", "partition": "3", "reason": "why", "event": "\ufffd{"}


@pytest.mark.parametrize("argv", [[], ["list"], ["list", "no.such.channel"], ["purge", CHANNEL]])
def test_wrong_arguments_are_a_usage_error(argv: list[str], monkeypatch) -> None:
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")

    with pytest.raises(SystemExit) as stopped:
        dead_letters.main(argv)

    assert stopped.value.code == 2


def test_the_broker_address_is_required(monkeypatch, capsys) -> None:
    monkeypatch.delenv("REDIS_URL", raising=False)

    with pytest.raises(SystemExit) as stopped:
        dead_letters.main(["list", CHANNEL])

    assert stopped.value.code == 2
    assert "REDIS_URL" in capsys.readouterr().err


def test_an_unreachable_broker_has_its_own_exit_code(monkeypatch, capsys) -> None:
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:1/0")

    assert dead_letters.main(["replay", CHANNEL]) == dead_letters.EXIT_UNAVAILABLE
    assert "Redis failed" in capsys.readouterr().err
