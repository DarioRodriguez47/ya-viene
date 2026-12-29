import importlib
from pathlib import Path

import grimp
import pytest
from importlinter.configuration import configure

from architecture.service_layers import ServiceLayersContract

configure()

SESSION = {"root_packages": ["yaviene_platform"]}


def write_service(root: Path, name: str, modules: dict[str, str]) -> None:
    for module, source in modules.items():
        path = root / name / f"{module.replace('.', '/')}.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source)
        for package in list(path.relative_to(root).parents)[:-1]:
            (root / package / "__init__.py").touch()


def is_kept(service: str) -> bool:
    contract = ServiceLayersContract(service, SESSION, {"service": service})
    return contract.check(grimp.ImportGraph(), verbose=False).kept


@pytest.fixture
def services_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.syspath_prepend(str(tmp_path))
    importlib.invalidate_caches()
    return tmp_path


def test_missing_service_is_skipped() -> None:
    assert is_kept("not_written_yet")


@pytest.mark.parametrize(
    ("name", "modules"),
    [
        (
            "well_layered",
            {
                "domain.bus": "from yaviene_platform.contracts import Direction",
                "application.use": "from well_layered.domain import bus",
                "infrastructure.store": "import redis\nfrom well_layered.application import use",
                "main": "from well_layered.infrastructure import store",
            },
        ),
        ("only_domain", {"domain.bus": "import dataclasses"}),
    ],
)
def test_accepts_inward_dependencies(
    services_root: Path, name: str, modules: dict[str, str]
) -> None:
    write_service(services_root, name, modules)

    assert is_kept(name)


@pytest.mark.parametrize(
    ("name", "modules"),
    [
        (
            "outward_domain",
            {"domain.bus": "from outward_domain.application import use", "application.use": ""},
        ),
        ("framework_in_domain", {"domain.bus": "import pydantic"}),
        ("adapter_in_application", {"application.use": "from yaviene_platform import publisher"}),
        (
            "entrypoint_wiring",
            {
                "entrypoints.api": "from entrypoint_wiring.infrastructure import store",
                "infrastructure.store": "",
            },
        ),
    ],
)
def test_rejects_outward_dependencies(
    services_root: Path, name: str, modules: dict[str, str]
) -> None:
    write_service(services_root, name, modules)

    assert not is_kept(name)
