#!/usr/bin/env python3
"""Runs `oasdiff breaking` on every OpenAPI document published at a base git ref.

Usage: python scripts/check_openapi.py BASE_REF [--repo PATH]
Exit status: 0 compatible, 1 incompatible, 2 misuse or oasdiff could not run.

Documents use relative `$ref`s to sibling folders, so both sides are mounted as full trees.
"""

import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from check_contracts import CONTRACTS_DIR, ContractError, materialise, parse_arguments

IMAGE = "tufin/oasdiff:v1.46.0"
INCOMPATIBLE = 1


def documents(root: Path) -> list[str]:
    """OpenAPI documents only: shared fragments such as problem.yaml have no `openapi` key."""
    return sorted(
        path.name
        for path in root.glob("openapi/*.yaml")
        if path.read_text(encoding="utf-8").startswith("openapi:")
    )


def oasdiff_command(base: Path, head: Path, name: str) -> list[str]:
    return [
        "docker", "run", "--rm",
        "-v", f"{base}:/base:ro",
        "-v", f"{head}:/revision:ro",
        IMAGE, "breaking", "--fail-on", "ERR",
        f"/base/openapi/{name}", f"/revision/openapi/{name}",
    ]  # fmt: skip


def check_document(base: Path, head: Path, name: str) -> int:
    contract = f"{CONTRACTS_DIR}/openapi/{name}"
    if not (head / "openapi" / name).is_file():
        print(f"BREAKING {contract} $: contract removed")
        return INCOMPATIBLE
    print(f"--- {contract}", flush=True)
    command = oasdiff_command(base, head, name)
    code = subprocess.run(command, stdin=subprocess.DEVNULL, check=False).returncode
    if code > INCOMPATIBLE:
        raise ContractError(f"oasdiff exited with {code} on {contract}")
    return code


def check(repo: Path, ref: str) -> int:
    with tempfile.TemporaryDirectory() as temporary:
        base = materialise(repo, ref, Path(temporary))
        head = (repo / CONTRACTS_DIR).resolve()
        results = [check_document(base, head, name) for name in documents(base)]
    print(f"{sum(results)} incompatible OpenAPI document(s) against {ref}")
    return max(results, default=0)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = parse_arguments(argv, "Check OpenAPI compatibility with oasdiff.")
    try:
        return check(arguments.repo, arguments.base_ref)
    except (ContractError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
