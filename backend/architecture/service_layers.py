"""import-linter contract holding the layering every service shares.

It builds its own import graph per service, so a service that has not been written yet is
skipped instead of failing the whole run.
"""

from importlib.util import find_spec
from typing import Any

import grimp
from importlinter import Contract, ContractCheck, fields, output
from importlinter.contracts.forbidden import ForbiddenContract
from importlinter.contracts.layers import LayersContract

PLATFORM = "yaviene_platform"
PURE_PLATFORM_MODULES = frozenset({"clock", "contracts", "geo", "network"})
FRAMEWORKS = (
    "asyncpg",
    "fastapi",
    "httpx",
    "opentelemetry",
    "pydantic",
    "pydantic_settings",
    "redis",
    "starlette",
)
# "a | b" keeps adapters and entrypoints independent: only main may wire them together.
LAYERS = ("(main)", "(entrypoints) | (infrastructure)", "(application)", "(domain)")
CORE_LAYERS = ("application", "domain")


class ServiceLayersContract(Contract):
    type_name = "service_layers"

    service = fields.StringField()

    def check(self, graph: grimp.ImportGraph, verbose: bool, **kwargs: Any) -> ContractCheck:
        service = str(self.service)
        if find_spec(service) is None:
            return ContractCheck(kept=True, warnings=[f"{service} does not exist yet, skipped."])
        service_graph = grimp.build_graph(
            service, PLATFORM, include_external_packages=True, cache_dir=None
        )
        results = [
            (rule, rule.check(service_graph, verbose))
            for rule in self._rules(service, service_graph)
        ]
        broken = [(rule, result) for rule, result in results if not result.kept]
        return ContractCheck(kept=not broken, metadata={"broken": broken})

    def render_broken_contract(self, check: ContractCheck) -> None:
        for rule, result in check.metadata["broken"]:
            output.print(rule.name)
            rule.render_broken_contract(result)

    def _rules(self, service: str, graph: grimp.ImportGraph) -> list[Contract]:
        session = {"root_packages": [service, PLATFORM], "include_external_packages": "True"}
        layers = LayersContract(
            f"{service}: dependencies point inwards",
            session,
            {"containers": [service], "layers": list(LAYERS)},
        )
        core = [f"{service}.{layer}" for layer in CORE_LAYERS]
        sources = [module for module in core if module in graph.modules]
        if not sources:
            return [layers]
        pure = {f"{PLATFORM}.{name}" for name in PURE_PLATFORM_MODULES}
        forbidden = [*FRAMEWORKS, *(graph.find_children(PLATFORM) - pure), f"{service}.settings"]
        purity = ForbiddenContract(
            f"{service}: the core is free of frameworks and adapters",
            session,
            {
                "source_modules": sources,
                "forbidden_modules": [name for name in forbidden if name in graph.modules],
                "allow_indirect_imports": "True",
            },
        )
        return [layers, purity]
