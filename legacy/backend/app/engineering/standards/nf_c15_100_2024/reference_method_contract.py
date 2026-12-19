
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


CONTRACT_VERSION = (
    "NF_C15_100_2024_REFERENCE_METHOD_CONTRACT_V1"
)

CONTRACT_STATUS = (
    "STRUCTURAL_CONTRACT_ONLY_"
    "NO_AMPACITY_TABLE_BOUND"
)


class StandardProfile(str, Enum):
    NF_C15_100_2024 = "NF_C15_100_2024"
    LEGACY_SCHNEIDER_2009 = (
        "LEGACY_SCHNEIDER_2009"
    )


class ReferenceMethod2024(str, Enum):
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C = "C"
    E = "E"
    F = "F"
    G = "G"
    D1 = "D1"
    D2 = "D2"


REFERENCE_METHOD_VALUES = frozenset(
    method.value
    for method in ReferenceMethod2024
)


MULTICORE_FAMILY_ALIASES = frozenset(
    {
        "multicore",
        "multi_core",
        "multi-core",
        "multiconductor",
        "multi_conductor",
        "cable_multiconducteur",
        "cable_multipolaire",
    }
)

SINGLE_CORE_FAMILY_ALIASES = frozenset(
    {
        "single_core",
        "single-core",
        "singlecore",
        "monocore",
        "mono_core",
        "1c",
        "insulated_conductors",
        "isolated_conductors",
        "conducteurs_isoles",
    }
)

TOUCHING_ARRANGEMENT_ALIASES = frozenset(
    {
        "touching",
        "jointif",
        "jointifs",
        "trefoil",
        "trefle",
        "flat_touching",
        "flat_jointif",
    }
)

SPACED_ARRANGEMENT_ALIASES = frozenset(
    {
        "spaced",
        "space",
        "espaced",
        "espace",
        "non_touching",
        "non_jointif",
        "flat_spaced",
        "spaced_from_wall",
    }
)

PERFORATED_TRAY_ALIASES = frozenset(
    {
        "perforated",
        "perforated_tray",
        "perfore",
        "perforee",
        "tray_perforated",
    }
)

NON_PERFORATED_TRAY_ALIASES = frozenset(
    {
        "non_perforated",
        "non_perforated_tray",
        "solid_bottom",
        "solid_tray",
        "non_perfore",
        "non_perforee",
    }
)

DUCT_BURIED_TYPE_ALIASES = frozenset(
    {
        "duct",
        "conduit",
        "buried_duct",
        "conduit_buried",
        "fourreau",
        "in_conduits",
        "underground_conduit",
    }
)

DIRECT_BURIED_TYPE_ALIASES = frozenset(
    {
        "direct",
        "direct_buried",
        "directly_buried",
        "enfoui_directement",
        "pose_directe",
    }
)


THERMAL_INSULATION_METHODS = frozenset(
    {
        "thermal_insulating_material_direct",
        "insulating_wall_direct",
        "conduit_in_thermal_insulation",
        "embedded_conduit_insulation",
        "conduit_in_insulated_wall",
    }
)

B1_B2_METHODS = frozenset(
    {
        "conduit",
        "embedded_conduit",
        "trunking",
        "false_ceiling",
        "building_void",
        "moulding",
        "conduit_on_or_in_wall",
        "conduit_on_wall",
        "conduit_in_wall",
    }
)

C_METHODS = frozenset(
    {
        "method_c",
        "c",
        "wall",
        "ceiling",
        "clipped_direct",
        "non_perforated_tray",
        "direct_on_wall",
    }
)

AIR_METHODS = frozenset(
    {
        "free_air",
        "perforated_tray",
        "ladder",
        "brackets",
        "cleats",
        "supports",
        "suspended",
        "vertical_tray",
        "free_air_single_core",
        "perforated_tray_single_core",
        "ladder_single_core",
        "brackets_single_core",
    }
)

D1_METHODS = frozenset(
    {
        "buried_duct",
        "buried_conduit",
        "conduit_buried",
        "fourreau",
        "duct_bank",
        "underground_conduit",
    }
)

D2_METHODS = frozenset(
    {
        "direct_buried",
        "in_ground",
        "soil",
        "directly_buried",
    }
)

GENERIC_BURIED_METHODS = frozenset(
    {
        "buried",
        "underground",
        "method_d",
        "d",
    }
)

GENERIC_B_METHODS = frozenset(
    {
        "method_b",
        "b",
    }
)


@dataclass(frozen=True)
class ReferenceMethodResolution:
    standard_profile: str
    reference_method: str
    resolution_source: str
    installation_method: str | None
    cable_family: str | None
    single_core_arrangement: str | None
    buried_installation_type: str | None
    tray_type: str | None
    contract_version: str = CONTRACT_VERSION
    contract_status: str = CONTRACT_STATUS
    ampacity_table_status: str = (
        "NOT_VERIFIED_AND_NOT_BOUND"
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "standard_profile":
                self.standard_profile,
            "reference_method":
                self.reference_method,
            "resolution_source":
                self.resolution_source,
            "installation_method":
                self.installation_method,
            "cable_family":
                self.cable_family,
            "single_core_arrangement":
                self.single_core_arrangement,
            "buried_installation_type":
                self.buried_installation_type,
            "tray_type":
                self.tray_type,
            "contract_version":
                self.contract_version,
            "contract_status":
                self.contract_status,
            "ampacity_table_status":
                self.ampacity_table_status,
        }


def _normalize_optional(value: Any) -> str | None:
    if value is None:
        return None

    normalized = str(value).strip().lower()

    if not normalized:
        return None

    return normalized


def _normalize_profile(
    standard_profile: Any,
) -> StandardProfile:
    normalized = str(
        standard_profile or ""
    ).strip().upper()

    try:
        profile = StandardProfile(
            normalized
        )

    except ValueError as exc:
        raise ValueError(
            "UNSUPPORTED_STANDARD_PROFILE: "
            f"{standard_profile!r}. "
            "Supported profiles: "
            "NF_C15_100_2024, "
            "LEGACY_SCHNEIDER_2009."
        ) from exc

    if (
        profile
        != StandardProfile.NF_C15_100_2024
    ):
        raise ValueError(
            "UNSUPPORTED_STANDARD_PROFILE_FOR_"
            "NF2024_RESOLVER: "
            f"{profile.value}. "
            "The legacy profile must remain isolated "
            "from the NF C 15-100-1:2024 resolver."
        )

    return profile


def _normalize_reference_method(
    reference_method: Any,
) -> ReferenceMethod2024 | None:
    if reference_method is None:
        return None

    normalized = str(
        reference_method
    ).strip().upper()

    if not normalized:
        return None

    try:
        return ReferenceMethod2024(
            normalized
        )

    except ValueError as exc:
        raise ValueError(
            "UNSUPPORTED_REFERENCE_METHOD_2024: "
            f"{reference_method!r}. "
            "Supported values: "
            + ", ".join(
                sorted(
                    REFERENCE_METHOD_VALUES
                )
            )
            + "."
        ) from exc


def _normalize_cable_family(
    cable_family: Any,
) -> str | None:
    normalized = _normalize_optional(
        cable_family
    )

    if normalized is None:
        return None

    if normalized in MULTICORE_FAMILY_ALIASES:
        return "multicore"

    if normalized in SINGLE_CORE_FAMILY_ALIASES:
        return "single_core"

    raise ValueError(
        "UNSUPPORTED_CABLE_FAMILY: "
        f"{cable_family!r}. "
        "Expected multicore or single_core."
    )


def _normalize_arrangement(
    arrangement: Any,
) -> str | None:
    normalized = _normalize_optional(
        arrangement
    )

    if normalized is None:
        return None

    if normalized in TOUCHING_ARRANGEMENT_ALIASES:
        return "touching"

    if normalized in SPACED_ARRANGEMENT_ALIASES:
        return "spaced"

    raise ValueError(
        "UNSUPPORTED_SINGLE_CORE_ARRANGEMENT: "
        f"{arrangement!r}. "
        "Expected touching, trefoil or spaced."
    )


def _normalize_tray_type(
    tray_type: Any,
) -> str | None:
    normalized = _normalize_optional(
        tray_type
    )

    if normalized is None:
        return None

    if normalized in PERFORATED_TRAY_ALIASES:
        return "perforated"

    if normalized in NON_PERFORATED_TRAY_ALIASES:
        return "non_perforated"

    raise ValueError(
        "UNSUPPORTED_TRAY_TYPE: "
        f"{tray_type!r}. "
        "Expected perforated or non_perforated."
    )


def _normalize_buried_type(
    buried_type: Any,
) -> str | None:
    normalized = _normalize_optional(
        buried_type
    )

    if normalized is None:
        return None

    if normalized in DUCT_BURIED_TYPE_ALIASES:
        return "duct"

    if normalized in DIRECT_BURIED_TYPE_ALIASES:
        return "direct_buried"

    raise ValueError(
        "UNSUPPORTED_BURIED_INSTALLATION_TYPE: "
        f"{buried_type!r}. "
        "Expected duct or direct_buried."
    )


def _air_candidates(
    cable_family: str | None,
    arrangement: str | None,
) -> set[ReferenceMethod2024]:
    if cable_family is None:
        return {
            ReferenceMethod2024.E,
            ReferenceMethod2024.F,
            ReferenceMethod2024.G,
        }

    if cable_family == "multicore":
        return {
            ReferenceMethod2024.E,
        }

    if arrangement is None:
        return {
            ReferenceMethod2024.F,
            ReferenceMethod2024.G,
        }

    if arrangement == "touching":
        return {
            ReferenceMethod2024.F,
        }

    return {
        ReferenceMethod2024.G,
    }


def _candidate_methods(
    *,
    installation_method: str,
    cable_family: str | None,
    arrangement: str | None,
    buried_type: str | None,
    tray_type: str | None,
) -> tuple[
    set[ReferenceMethod2024],
    str,
]:
    upper_method = installation_method.upper()

    if upper_method in REFERENCE_METHOD_VALUES:
        return {
            ReferenceMethod2024(
                upper_method
            )
        }, "DIRECT_REFERENCE_METHOD_ALIAS"

    if installation_method in THERMAL_INSULATION_METHODS:
        if cable_family is None:
            return {
                ReferenceMethod2024.A1,
                ReferenceMethod2024.A2,
            }, "THERMAL_INSULATION_REQUIRES_CABLE_FAMILY"

        return {
            (
                ReferenceMethod2024.A1
                if cable_family == "single_core"
                else ReferenceMethod2024.A2
            )
        }, "THERMAL_INSULATION_AND_CABLE_FAMILY"

    if (
        installation_method in B1_B2_METHODS
        or installation_method
        in GENERIC_B_METHODS
    ):
        if cable_family is None:
            return {
                ReferenceMethod2024.B1,
                ReferenceMethod2024.B2,
            }, "B1_B2_REQUIRES_CABLE_FAMILY"

        return {
            (
                ReferenceMethod2024.B1
                if cable_family == "single_core"
                else ReferenceMethod2024.B2
            )
        }, "CONDUIT_AND_CABLE_FAMILY"

    if installation_method in C_METHODS:
        return {
            ReferenceMethod2024.C,
        }, "DIRECT_C_INSTALLATION"

    if installation_method == "cable_tray":
        if tray_type is None:
            return {
                ReferenceMethod2024.C,
                ReferenceMethod2024.E,
                ReferenceMethod2024.F,
                ReferenceMethod2024.G,
            }, "CABLE_TRAY_REQUIRES_TRAY_TYPE"

        if tray_type == "non_perforated":
            return {
                ReferenceMethod2024.C,
            }, "NON_PERFORATED_TRAY"

        return (
            _air_candidates(
                cable_family,
                arrangement,
            ),
            "PERFORATED_TRAY_AIR_RESOLUTION",
        )

    if installation_method in AIR_METHODS:
        return (
            _air_candidates(
                cable_family,
                arrangement,
            ),
            "AIR_INSTALLATION_RESOLUTION",
        )

    if installation_method in D1_METHODS:
        return {
            ReferenceMethod2024.D1,
        }, "BURIED_DUCT_INSTALLATION"

    if installation_method in D2_METHODS:
        return {
            ReferenceMethod2024.D2,
        }, "DIRECT_BURIED_INSTALLATION"

    if installation_method in GENERIC_BURIED_METHODS:
        if buried_type is None:
            return {
                ReferenceMethod2024.D1,
                ReferenceMethod2024.D2,
            }, "GENERIC_BURIED_REQUIRES_INSTALLATION_TYPE"

        return {
            (
                ReferenceMethod2024.D1
                if buried_type == "duct"
                else ReferenceMethod2024.D2
            )
        }, "GENERIC_BURIED_WITH_INSTALLATION_TYPE"

    raise ValueError(
        "UNSUPPORTED_INSTALLATION_METHOD_2024: "
        f"{installation_method!r}."
    )


def resolve_reference_method_2024(
    *,
    standard_profile: Any,
    reference_method: Any = None,
    installation_method: Any = None,
    cable_family: Any = None,
    single_core_arrangement: Any = None,
    buried_installation_type: Any = None,
    tray_type: Any = None,
) -> ReferenceMethodResolution:
    """
    Resolve a NF C 15-100-1:2024 reference method.

    This resolver is intentionally fail-closed.

    It only resolves the structural reference method.
    It does not select or validate any ampacity table.
    """
    profile = _normalize_profile(
        standard_profile
    )

    explicit_method = (
        _normalize_reference_method(
            reference_method
        )
    )

    normalized_installation = (
        _normalize_optional(
            installation_method
        )
    )

    normalized_family = (
        _normalize_cable_family(
            cable_family
        )
    )

    normalized_arrangement = (
        _normalize_arrangement(
            single_core_arrangement
        )
    )

    normalized_buried_type = (
        _normalize_buried_type(
            buried_installation_type
        )
    )

    normalized_tray_type = (
        _normalize_tray_type(
            tray_type
        )
    )

    if (
        normalized_arrangement is not None
        and normalized_family == "multicore"
    ):
        raise ValueError(
            "INCONSISTENT_SINGLE_CORE_ARRANGEMENT: "
            "an arrangement cannot be applied to a "
            "multicore cable."
        )

    if normalized_installation is None:
        if explicit_method is None:
            raise ValueError(
                "REFERENCE_METHOD_OR_INSTALLATION_"
                "METHOD_REQUIRED"
            )

        resolved = explicit_method
        resolution_source = (
            "EXPLICIT_REFERENCE_METHOD"
        )

    else:
        candidates, candidate_source = (
            _candidate_methods(
                installation_method=(
                    normalized_installation
                ),
                cable_family=normalized_family,
                arrangement=(
                    normalized_arrangement
                ),
                buried_type=(
                    normalized_buried_type
                ),
                tray_type=(
                    normalized_tray_type
                ),
            )
        )

        if explicit_method is not None:
            if explicit_method not in candidates:
                raise ValueError(
                    "REFERENCE_METHOD_CONFLICT: "
                    f"explicit={explicit_method.value}, "
                    "candidates="
                    + ",".join(
                        sorted(
                            method.value
                            for method in candidates
                        )
                    )
                    + "."
                )

            resolved = explicit_method
            resolution_source = (
                "EXPLICIT_METHOD_VALIDATED_AGAINST_"
                + candidate_source
            )

        elif len(candidates) == 1:
            resolved = next(
                iter(candidates)
            )

            resolution_source = (
                candidate_source
            )

        else:
            raise ValueError(
                "AMBIGUOUS_REFERENCE_METHOD_2024: "
                f"installation_method="
                f"{normalized_installation!r}; "
                "candidates="
                + ",".join(
                    sorted(
                        method.value
                        for method in candidates
                    )
                )
                + ". Provide the missing discriminator "
                "or an explicit reference_method."
            )

    return ReferenceMethodResolution(
        standard_profile=profile.value,
        reference_method=resolved.value,
        resolution_source=resolution_source,
        installation_method=(
            normalized_installation
        ),
        cable_family=normalized_family,
        single_core_arrangement=(
            normalized_arrangement
        ),
        buried_installation_type=(
            normalized_buried_type
        ),
        tray_type=normalized_tray_type,
    )
