import json
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

import check_openapi
from check_contracts import ContractError, compare_trees, main

REPO = Path(__file__).resolve().parents[2]
EVENT = "events/position-reported.schema.json"
ENVELOPE = "events/envelope.schema.json"
LIVE = "websocket/live-message.schema.json"
Mutation = Callable[[dict[str, Any]], object]


@pytest.fixture
def trees(tmp_path: Path) -> tuple[Path, Path]:
    for side in ("base", "head"):
        shutil.copytree(REPO / "contracts", tmp_path / side)
    return tmp_path / "base", tmp_path / "head"


def edit(root: Path, file: str, mutate: Mutation) -> None:
    path = root / file
    document = json.loads(path.read_text(encoding="utf-8"))
    mutate(document)
    path.write_text(json.dumps(document), encoding="utf-8")


def findings(trees: tuple[Path, Path], file: str) -> list[tuple[str, str]]:
    return [(item.path, item.reason) for item in compare_trees(*trees) if item.contract == file]


def drop_required(document: dict[str, Any]) -> None:
    document["required"].remove("speedKmh")
    del document["properties"]["speedKmh"]


def test_equal_trees_are_compatible(trees: tuple[Path, Path]) -> None:
    assert list(compare_trees(*trees)) == []


def test_removing_a_required_field_names_contract_and_path(trees: tuple[Path, Path]) -> None:
    edit(trees[1], EVENT, drop_required)

    assert findings(trees, EVENT) == [
        ("$.properties.speedKmh", "property removed"),
        ("$.properties.speedKmh", "required property removed"),
    ]


@pytest.mark.parametrize(
    ("mutate", "reason"),
    [
        (lambda s: s["required"].remove("speedKmh"), "required property made optional"),
        (lambda s: s["properties"].update(extra={"type": "string"}), "closed object"),
        (lambda s: s["properties"]["speedKmh"].update(type="integer"), "type narrowed"),
        (lambda s: s["properties"]["speedKmh"].update(type=["number", "null"]), "type widened"),
        (lambda s: s["properties"]["speedKmh"].update(type="string"), "type changed"),
        (lambda s: s["properties"]["speedKmh"].pop("type"), "type widened"),
        (lambda s: s["properties"]["direction"]["enum"].pop(), "enum value removed"),
        (lambda s: s["properties"]["direction"]["enum"].append("east"), "enum value added"),
        (lambda s: s["properties"]["speedKmh"].update(maximum=90), "`maximum` tightened"),
        (lambda s: s["properties"]["speedKmh"].update(maximum=200), "`maximum` loosened"),
        (lambda s: s["properties"]["speedKmh"].update(minimum=5), "`minimum` tightened"),
        (lambda s: s["properties"]["speedKmh"].pop("minimum"), "`minimum` loosened"),
        (lambda s: s["properties"]["vehicleId"].update(maxLength=9), "`maxLength` tightened"),
        (lambda s: s["properties"]["vehicleId"].pop("pattern"), "`pattern` removed"),
        (lambda s: s["properties"]["tripId"].update(format="uri"), "`format` changed"),
        (lambda s: s.update(additionalProperties=True), "`additionalProperties` changed"),
        (lambda s: s.update(unevaluatedProperties=False), "`unevaluatedProperties` added"),
    ],
)
def test_incompatible_event_change(trees: tuple[Path, Path], mutate: Mutation, reason: str) -> None:
    edit(trees[1], EVENT, mutate)

    assert any(reason in found for _, found in findings(trees, EVENT))


def test_making_a_property_required_is_incompatible(trees: tuple[Path, Path]) -> None:
    edit(trees[1], ENVELOPE, lambda s: s["required"].append("traceparent"))

    assert "became required" in findings(trees, ENVELOPE)[0][1]


@pytest.mark.parametrize(
    ("file", "mutate"),
    [
        (EVENT, lambda s: s.update(description="reworded", title="Other")),
        (EVENT, lambda s: s["required"].reverse()),
        (ENVELOPE, lambda s: s["properties"]["type"]["enum"].append("line.changed")),
        (ENVELOPE, lambda s: s["properties"]["data"].update(properties={"a": {}})),
    ],
)
def test_compatible_change(trees: tuple[Path, Path], file: str, mutate: Mutation) -> None:
    edit(trees[1], file, mutate)

    assert findings(trees, file) == []


def test_items_are_compared(trees: tuple[Path, Path]) -> None:
    file = "events/arrivals-predicted.schema.json"
    edit(trees[1], file, lambda s: s["properties"]["arrivals"]["items"]["required"].pop())

    assert findings(trees, file)[0][0] == "$.properties.arrivals.items.properties.latestAt"


def test_websocket_follows_refs_into_events(trees: tuple[Path, Path]) -> None:
    edit(trees[1], "events/vehicle-moved.schema.json", lambda s: s["required"].remove("lineId"))

    paths = [path for path, _ in findings(trees, LIVE)]

    assert "$.oneOf[vehicle].properties.vehicle.properties.lineId" in paths
    assert "$.oneOf[snapshot].properties.vehicles.items.properties.lineId" in paths


@pytest.mark.parametrize(
    ("mutate", "reason"),
    [
        (lambda s: s["oneOf"].pop(), "variant removed"),
        (lambda s: s["oneOf"].append({"type": "object"}), "variant added"),
    ],
)
def test_websocket_variants(trees: tuple[Path, Path], mutate: Mutation, reason: str) -> None:
    edit(trees[1], LIVE, mutate)

    assert any(reason in found for _, found in findings(trees, LIVE))


def test_removed_contract(trees: tuple[Path, Path]) -> None:
    (trees[1] / LIVE).unlink()

    assert findings(trees, LIVE) == [("$", "contract removed")]


@pytest.mark.parametrize("ref", ["#/$defs/Missing", "../../outside.json", "#/$defs/Snapshot"])
def test_unusable_refs_are_errors(trees: tuple[Path, Path], ref: str) -> None:
    edit(trees[1], LIVE, lambda s: s["$defs"].update(Snapshot={"$ref": ref}))

    with pytest.raises(ContractError):
        list(compare_trees(*trees))


def git(repo: Path, *arguments: str) -> None:
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    command = ["git", "-C", str(repo), *identity, "-c", "commit.gpgsign=false", *arguments]
    subprocess.run(command, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(REPO / "contracts", tmp_path / "contracts")
    git(tmp_path, "init", "--initial-branch=main")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-m", "Publish contracts")
    return tmp_path


def test_against_a_git_ref(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    arguments = ["main", "--repo", str(repo)]
    assert main(arguments) == 0

    edit(repo / "contracts", EVENT, drop_required)

    assert main(arguments) == 1
    assert f"BREAKING contracts/{EVENT} $.properties.speedKmh" in capsys.readouterr().out


def test_new_envelope_version_allows_event_changes_only(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edit(repo / "contracts", EVENT, drop_required)
    edit(repo / "contracts", ENVELOPE, lambda s: s["properties"]["version"].update(const=2))
    assert main(["main", "--repo", str(repo)]) == 0
    assert "allowed by the new envelope version" in capsys.readouterr().out

    edit(repo / "contracts", LIVE, lambda s: s["oneOf"].pop())

    assert main(["main", "--repo", str(repo)]) == 1


def test_lowered_envelope_version_is_incompatible(repo: Path) -> None:
    edit(repo / "contracts", ENVELOPE, lambda s: s["properties"]["version"].update(const=0))

    assert main(["main", "--repo", str(repo)]) == 1


@pytest.mark.parametrize("arguments", [[], ["no-such-ref"], ["main", "--bogus"]])
def test_misuse_exits_with_2(repo: Path, arguments: list[str]) -> None:
    try:
        code: object = main([*arguments, "--repo", str(repo)])
    except SystemExit as stop:
        code = stop.code

    assert code == 2


def test_openapi_documents_exclude_shared_fragments() -> None:
    names = check_openapi.documents(REPO / "contracts")

    assert names == ["arrivals.yaml", "ingestion.yaml", "live.yaml", "network.yaml"]


@pytest.mark.parametrize(("exit_code", "expected"), [(0, 0), (1, 1), (102, 2)])
def test_openapi_exit_codes(
    repo: Path, monkeypatch: pytest.MonkeyPatch, exit_code: int, expected: int
) -> None:
    real = subprocess.run

    def fake(command: list[str], **options: Any) -> subprocess.CompletedProcess[Any]:
        if command[0] != "docker":
            return real(command, **options)
        return subprocess.CompletedProcess(command, exit_code)

    monkeypatch.setattr(subprocess, "run", fake)

    assert check_openapi.main(["main", "--repo", str(repo)]) == expected
