"""Registry of standard modules."""

from __future__ import annotations

from elec_engine.core.errors import InvalidInputError
from elec_engine.data.spec import TableSpec
from elec_engine.standards.base import StandardModule

_REGISTRY: dict[str, StandardModule] = {}


def register(module: StandardModule) -> StandardModule:
    if module.id in _REGISTRY:
        raise ValueError(f"Standard module {module.id!r} is already registered")
    if module.extends is not None and module.extends not in _REGISTRY:
        raise ValueError(f"Standard module {module.id!r} extends unknown module {module.extends!r}")
    for spec in module.required_tables:
        if spec.standard != module.id:
            raise ValueError(
                f"Table {spec.table_id!r} belongs to {spec.standard!r}, not {module.id!r}"
            )
    _REGISTRY[module.id] = module
    return module


def get_standard(module_id: str) -> StandardModule:
    _load_builtin_modules()
    try:
        return _REGISTRY[module_id]
    except KeyError:
        raise InvalidInputError(f"Unknown standard module {module_id!r}") from None


def available_standards() -> list[StandardModule]:
    _load_builtin_modules()
    return sorted(_REGISTRY.values(), key=lambda module: module.id)


def find_table_spec(table_id: str) -> TableSpec:
    for module in available_standards():
        for spec in module.required_tables:
            if spec.table_id == table_id:
                return spec
    raise InvalidInputError(f"No module requires a table {table_id!r}")


def _load_builtin_modules() -> None:
    # Imported for their registration side effect. National modules import the
    # module they extend, so the import order here does not matter.
    from elec_engine.standards import bs_7671, iec, nec, nf_c_15_100  # noqa: F401
