#!/usr/bin/env python3
"""Fails when an event or WebSocket JSON Schema stops being compatible with a base git ref.

Usage: python scripts/check_contracts.py BASE_REF [--repo PATH]
Exit status: 0 compatible, 1 incompatible, 2 misuse or unreadable contracts.

Policy: full compatibility. Producers write messages and consumers read them; during a rolling
deploy, or when a stream or dead-letter entry is read late, either side may be the older one.
So a new consumer must accept old messages and an old consumer must accept new ones. Hence
all of these are incompatible:

* property removed, or added to an object with `additionalProperties: false` (or to one that
  constrains extra properties with a schema): strict old consumers reject it, even if optional;
* property made required (old messages lack it) or no longer required (old consumers need it);
* type, const, format, pattern or `additionalProperties` changed, narrowed or widened;
* enum value removed (old messages still carry it) or added (old consumers do not know it);
* limit tightened (old messages may exceed it) or loosened (old consumers reject the new values);
* `oneOf`, `anyOf` or `allOf` variant added or removed; a contract file removed;
* any change to a keyword this script does not understand.

Compatible: annotations (title, description, examples...), new contract files, a new optional
property on an open object, and a new value of the envelope `type` (a new event type travels on
its own stream, which no old consumer reads).

Raising the envelope `version` const permits breaking changes under contracts/events. It does not
permit them under contracts/websocket, whose clients never see the envelope. `$ref`s are followed,
so a WebSocket message keeps its clients safe by inlining the shape it still sends.
"""

import argparse
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

CONTRACTS_DIR = "contracts"
PATTERNS = ("events/*.schema.json", "websocket/*.schema.json")
ENVELOPE = "events/envelope.schema.json"
VERSIONED_PREFIX = "events/"
ANNOTATIONS = frozenset(
    {"$schema", "$id", "$defs", "$comment", "title", "description", "examples", "default",
     "deprecated"}
)  # fmt: skip


class ContractError(Exception):
    """The contracts of one side cannot be read."""


@dataclass(frozen=True)
class Finding:
    contract: str
    path: str
    reason: str

    def __str__(self) -> str:
        return f"{CONTRACTS_DIR}/{self.contract} {self.path}: {self.reason}"


@dataclass(frozen=True)
class Node:
    """A schema together with the file its relative `$ref`s start from."""

    root: Path
    file: str
    schema: Any


@dataclass(frozen=True)
class Pair:
    contract: str
    path: str
    base: Node
    head: Node
    trail: frozenset[tuple[str, str]] = frozenset()

    def values(self, keyword: str, default: Any = None) -> tuple[Any, Any]:
        return self.base.schema.get(keyword, default), self.head.schema.get(keyword, default)

    def descend(self, segment: str, base: Any, head: Any) -> "Pair":
        return replace(
            self,
            path=f"{self.path}.{segment}",
            base=replace(self.base, schema=base),
            head=replace(self.head, schema=head),
        )

    def finding(self, reason: str, segment: str = "") -> Finding:
        path = f"{self.path}.{segment}" if segment else self.path
        return Finding(self.contract, path, reason)


Rule = Callable[[Pair, str], Iterator[Finding]]


def load(root: Path, file: str) -> Any:
    try:
        return json.loads((root / file).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ContractError(f"cannot read {file}: {error}") from error


def pointer(document: Any, fragment: str, file: str) -> Any:
    target = document
    for token in filter(None, fragment.split("/")):
        key = token.replace("~1", "/").replace("~0", "~")
        if not isinstance(target, dict) or key not in target:
            raise ContractError(f"unresolved $ref: {file}#{fragment}")
        target = target[key]
    return target


def resolve_file(node: Node, name: str) -> str:
    if not name:
        return node.file
    path = ((node.root / node.file).parent / name).resolve()
    if not path.is_relative_to(node.root.resolve()):
        raise ContractError(f"$ref leaves the contracts folder: {name}")
    return path.relative_to(node.root.resolve()).as_posix()


def expand(node: Node) -> tuple[Node, str]:
    """Follows a chain of `$ref`s. Returns the target and the address of the last one."""
    address = ""
    seen: set[str] = set()
    while isinstance(node.schema, dict) and "$ref" in node.schema:
        name, _, fragment = node.schema["$ref"].partition("#")
        file = resolve_file(node, name)
        address = f"{file}#{fragment}"
        if address in seen:
            raise ContractError(f"circular $ref: {address}")
        seen.add(address)
        siblings = {key: value for key, value in node.schema.items() if key != "$ref"}
        target = pointer(load(node.root, file), fragment, file)
        node = Node(node.root, file, {**target, **siblings})
    return node, address


def compare(pair: Pair) -> Iterator[Finding]:
    base, base_address = expand(pair.base)
    head, head_address = expand(pair.head)
    if not (isinstance(base.schema, dict) and isinstance(head.schema, dict)):
        if base.schema != head.schema:
            yield pair.finding("schema changed")
        return
    step = (base_address, head_address)
    if any(step) and step in pair.trail:
        return
    expanded = replace(pair, base=base, head=head, trail=pair.trail | {step})
    for keyword in sorted((base.schema.keys() | head.schema.keys()) - ANNOTATIONS):
        yield from RULES.get(keyword, unchanged)(expanded, keyword)


def unchanged(pair: Pair, keyword: str) -> Iterator[Finding]:
    before, after = pair.values(keyword)
    if before == after:
        return
    verb = "added" if before is None else "removed" if after is None else "changed"
    yield pair.finding(f"`{keyword}` {verb}: {json.dumps(before)} -> {json.dumps(after)}")


def properties_rule(pair: Pair, keyword: str) -> Iterator[Finding]:
    before, after = pair.values(keyword, {})
    for name in sorted(before.keys() - after.keys()):
        yield pair.finding("property removed", f"properties.{name}")
    is_open = pair.base.schema.get("additionalProperties", True) is True
    for name in sorted(set() if is_open else after.keys() - before.keys()):
        reason = "property added to a closed object, old consumers reject it"
        yield pair.finding(reason, f"properties.{name}")
    for name in sorted(before.keys() & after.keys()):
        yield from compare(pair.descend(f"properties.{name}", before[name], after[name]))


def required_rule(pair: Pair, keyword: str) -> Iterator[Finding]:
    before, after = (set(value) for value in pair.values(keyword, []))
    remaining = pair.head.schema.get("properties", {})
    for name in sorted(before - after):
        reason = "made optional" if name in remaining else "removed"
        yield pair.finding(f"required property {reason}", f"properties.{name}")
    for name in sorted(after - before):
        yield pair.finding("property became required, old messages lack it", f"properties.{name}")


def additional_rule(pair: Pair, keyword: str) -> Iterator[Finding]:
    before, after = pair.values(keyword, True)
    if isinstance(before, dict) and isinstance(after, dict):
        yield from compare(pair.descend(keyword, before, after))
        return
    if before != after:
        yield pair.finding(f"`{keyword}` changed: {json.dumps(before)} -> {json.dumps(after)}")


def items_rule(pair: Pair, keyword: str) -> Iterator[Finding]:
    before, after = pair.values(keyword)
    if before is None or after is None:
        yield from unchanged(pair, keyword)
        return
    yield from compare(pair.descend(keyword, before, after))


def type_set(value: Any) -> frozenset[str]:
    """Every type accepted: `number` includes `integer`, and no `type` accepts anything."""
    every = ["array", "boolean", "null", "number", "object", "string"]
    names = every if value is None else [value] if isinstance(value, str) else value
    return frozenset(names) | ({"integer"} if "number" in names else set())


def type_rule(pair: Pair, keyword: str) -> Iterator[Finding]:
    raw_before, raw_after = pair.values(keyword)
    before, after = type_set(raw_before), type_set(raw_after)
    if before == after:
        return
    change = "narrowed" if after < before else "widened" if before < after else "changed"
    yield pair.finding(f"type {change}: {json.dumps(raw_before)} -> {json.dumps(raw_after)}")


def enum_rule(pair: Pair, keyword: str) -> Iterator[Finding]:
    before, after = pair.values(keyword)
    if before is None or after is None:
        yield from unchanged(pair, keyword)
        return
    for value in (item for item in before if item not in after):
        yield pair.finding(f"enum value removed: {json.dumps(value)}")
    if (pair.contract, pair.path) == (ENVELOPE, "$.properties.type"):
        return
    for value in (item for item in after if item not in before):
        yield pair.finding(f"enum value added: {json.dumps(value)}")


def limit_rule(direction: int) -> Rule:
    """`direction` is +1 when raising the limit tightens it (minimums), -1 for maximums."""

    def rule(pair: Pair, keyword: str) -> Iterator[Finding]:
        before, after = pair.values(keyword)
        if before == after:
            return
        tightened = before is None or (after is not None and (after - before) * direction > 0)
        change = "tightened" if tightened else "loosened"
        yield pair.finding(f"`{keyword}` {change}: {json.dumps(before)} -> {json.dumps(after)}")

    return rule


def variants(node: Node, branches: Sequence[Any]) -> dict[str, Any]:
    """Names each branch by its `type` const, else its `$ref`, else its position."""
    named: dict[str, Any] = {}
    for index, branch in enumerate(branches):
        target = expand(replace(node, schema=branch))[0].schema
        tag = target.get("properties", {}).get("type", {}).get("const")
        named[str(tag or branch.get("$ref") or index)] = branch
    return named


def combinator_rule(pair: Pair, keyword: str) -> Iterator[Finding]:
    before, after = pair.values(keyword, [])
    old, new = variants(pair.base, before), variants(pair.head, after)
    for name in sorted(old.keys() - new.keys()):
        yield pair.finding(f"`{keyword}` variant removed", f"{keyword}[{name}]")
    for name in sorted(new.keys() - old.keys()):
        yield pair.finding(f"`{keyword}` variant added", f"{keyword}[{name}]")
    for name in sorted(old.keys() & new.keys()):
        yield from compare(pair.descend(f"{keyword}[{name}]", old[name], new[name]))


RULES: Mapping[str, Rule] = {
    "properties": properties_rule,
    "required": required_rule,
    "additionalProperties": additional_rule,
    "items": items_rule,
    "type": type_rule,
    "enum": enum_rule,
    **dict.fromkeys(("oneOf", "anyOf", "allOf"), combinator_rule),
    **dict.fromkeys(
        ("minimum", "exclusiveMinimum", "minLength", "minItems", "minProperties"), limit_rule(1)
    ),
    **dict.fromkeys(
        ("maximum", "exclusiveMaximum", "maxLength", "maxItems", "maxProperties"), limit_rule(-1)
    ),
}


def contract_files(root: Path) -> set[str]:
    return {path.relative_to(root).as_posix() for glob in PATTERNS for path in root.glob(glob)}


def compare_trees(base: Path, head: Path) -> Iterator[Finding]:
    present = contract_files(head)
    for file in sorted(contract_files(base)):
        if file not in present:
            yield Finding(file, "$", "contract removed")
            continue
        old, new = Node(base, file, load(base, file)), Node(head, file, load(head, file))
        yield from compare(Pair(file, "$", old, new))


def envelope_version(root: Path) -> int | None:
    if not (root / ENVELOPE).is_file():
        return None
    version = load(root, ENVELOPE).get("properties", {}).get("version", {}).get("const")
    return version if isinstance(version, int) else None


def version_raised(base: Path, head: Path) -> bool:
    before, after = envelope_version(base), envelope_version(head)
    return before is not None and after is not None and after > before


def materialise(repo: Path, ref: str, destination: Path) -> Path:
    """Extracts the contracts of `ref` into `destination` without touching the worktree."""
    command = ["git", "-C", str(repo), "archive", "--format=tar", ref, "--", CONTRACTS_DIR]
    done = subprocess.run(command, capture_output=True, check=False)
    if done.returncode != 0:
        raise ContractError(f"git archive {ref}: {done.stderr.decode(errors='replace').strip()}")
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        archive.extractall(destination, filter="data")
    return destination / CONTRACTS_DIR


def parse_arguments(argv: Sequence[str] | None, description: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("base_ref", help="git ref holding the published contracts")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    return parser.parse_args(argv)


def check(repo: Path, ref: str) -> int:
    head = repo / CONTRACTS_DIR
    if not head.is_dir():
        raise ContractError(f"no contracts folder in {repo}")
    with tempfile.TemporaryDirectory() as temporary:
        base = materialise(repo, ref, Path(temporary))
        findings = list(compare_trees(base, head))
        raised = version_raised(base, head)
    waived = [item for item in findings if raised and item.contract.startswith(VERSIONED_PREFIX)]
    breaking = [item for item in findings if item not in waived]
    for item in waived:
        print(f"allowed by the new envelope version: {item}")
    for item in breaking:
        print(f"BREAKING {item}")
    print(f"{len(breaking)} incompatible change(s) against {ref}")
    return 1 if breaking else 0


def main(argv: Sequence[str] | None = None) -> int:
    arguments = parse_arguments(argv, "Check event and WebSocket schema compatibility.")
    try:
        return check(arguments.repo, arguments.base_ref)
    except ContractError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
