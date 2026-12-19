from __future__ import annotations

import inspect
import json
import math
import random
import sys
import traceback
from pathlib import Path
from typing import Any

from app.engineering.cable_sizing_premium import (
    cable_sizing_premium_engine as engine,
)

from app.engineering.iec_ampacity import (
    iec_ampacity_tables as iec,
)

from app.engineering.standards.schneider_nfc import (
    cable_reference_tables as schneider,
)


RANDOM_SEED = 20260618
RANDOM_SELECTION_CASES = 20_000
RANDOM_ENGINE_CASES = 250

FAILURES: list[dict[str, Any]] = []

COUNTERS = {
    "direct_configurations": 0,
    "supported_configurations": 0,
    "unsupported_configurations": 0,
    "structural_checks": 0,
    "boundary_checks": 0,
    "random_selection_checks": 0,
    "adapter_checks": 0,
    "invalid_input_checks": 0,
    "engine_checks": 0,
}


def heading(title: str) -> None:
    print()
    print("=" * 118)
    print(title)
    print("=" * 118)


def record_failure(
    category: str,
    message: str,
    **details: Any,
) -> None:
    failure = {
        "category": category,
        "message": message,
        **details,
    }

    FAILURES.append(failure)

    if len(FAILURES) <= 30:
        print()
        print("FAILURE")
        print(
            json.dumps(
                failure,
                indent=2,
                ensure_ascii=False,
                default=str,
            )
        )


def normalize_table(
    table: Any,
) -> dict[float, float]:
    if not isinstance(table, dict):
        raise TypeError(
            "Ampacity table must be a dictionary"
        )

    normalized: dict[float, float] = {}

    for raw_section, raw_ampacity in table.items():
        section = float(raw_section)
        ampacity = float(raw_ampacity)

        if section in normalized:
            raise ValueError(
                f"Duplicate section: {section}"
            )

        normalized[section] = ampacity

    return dict(
        sorted(normalized.items())
    )


def oracle_selection(
    table: dict[float, float],
    required_ampacity: float,
) -> tuple[float, float] | None:
    for section, ampacity in table.items():
        if ampacity >= required_ampacity:
            return section, ampacity

    return None


def normalize_selector_result(
    result: Any,
) -> tuple[float, float] | None:
    if result is None:
        return None

    if isinstance(result, dict):
        section = (
            result.get("section_mm2")
            or result.get("section")
        )

        ampacity = (
            result.get("ampacity_a")
            or result.get("ampacity")
        )

        if section is None:
            return None

        return (
            float(section),
            float(ampacity),
        )

    if isinstance(result, (tuple, list)):
        if not result:
            return None

        section = result[0]

        if section is None:
            return None

        ampacity = (
            result[1]
            if len(result) > 1
            else None
        )

        return (
            float(section),
            (
                float(ampacity)
                if ampacity is not None
                else math.nan
            ),
        )

    if isinstance(result, (int, float)):
        return float(result), math.nan

    raise TypeError(
        "Unsupported selector result type: "
        f"{type(result).__name__}"
    )


def actual_selection(
    table: dict[float, float],
    required_ampacity: float,
) -> tuple[float, float] | None:
    try:
        result = schneider.select_section_from_table(
            table,
            required_ampacity,
        )

    except ValueError:
        if required_ampacity > max(
            table.values()
        ):
            return None

        raise

    return normalize_selector_result(result)


def selections_match(
    expected: tuple[float, float] | None,
    actual: tuple[float, float] | None,
) -> bool:
    if expected is None:
        return actual is None

    if actual is None:
        return False

    expected_section, expected_ampacity = expected
    actual_section, actual_ampacity = actual

    if actual_section != expected_section:
        return False

    if not math.isnan(actual_ampacity):
        if actual_ampacity != expected_ampacity:
            return False

    return True


def find_key(
    value: Any,
    target_key: str,
) -> Any:
    if isinstance(value, dict):
        if target_key in value:
            return value[target_key]

        for nested_value in value.values():
            found = find_key(
                nested_value,
                target_key,
            )

            if found is not None:
                return found

    elif isinstance(value, list):
        for nested_value in value:
            found = find_key(
                nested_value,
                target_key,
            )

            if found is not None:
                return found

    return None


def build_direct_configurations() -> list[dict[str, Any]]:
    configurations = []

    for is_buried in (False, True):
        letters = (
            ("D",)
            if is_buried
            else ("B", "C", "E", "F")
        )

        for letter in letters:
            for material in (
                "copper",
                "aluminium",
            ):
                for insulation in (
                    "pvc",
                    "xlpe",
                ):
                    for loaded in (2, 3):
                        configurations.append(
                            {
                                "is_buried": is_buried,
                                "selection_letter": letter,
                                "conductor_material": material,
                                "insulation_type": insulation,
                                "loaded_conductors": loaded,
                            }
                        )

    return configurations


def configuration_name(
    configuration: dict[str, Any],
) -> str:
    return (
        f"{'D' if configuration['is_buried'] else configuration['selection_letter']}"
        f"_{configuration['conductor_material']}"
        f"_{configuration['insulation_type']}"
        f"_{configuration['loaded_conductors']}"
    ).upper()


def audit_direct_tables() -> list[dict[str, Any]]:
    heading("1. MATRICE DIRECTE SCHNEIDER")

    supported_tables = []

    for configuration in build_direct_configurations():
        COUNTERS["direct_configurations"] += 1

        name = configuration_name(
            configuration
        )

        try:
            raw_table = (
                schneider.schneider_ampacity_table(
                    **configuration
                )
            )

        except ValueError as exc:
            COUNTERS[
                "unsupported_configurations"
            ] += 1

            if "UNSUPPORTED" not in str(exc):
                record_failure(
                    "DIRECT_CONFIGURATION",
                    "Unsupported combination did not return an explicit error",
                    configuration=name,
                    error=str(exc),
                )

            continue

        COUNTERS[
            "supported_configurations"
        ] += 1

        try:
            table = normalize_table(raw_table)

        except Exception as exc:
            record_failure(
                "TABLE_NORMALIZATION",
                str(exc),
                configuration=name,
            )
            continue

        sections = list(table.keys())
        ampacities = list(table.values())

        checks = {
            "not_empty": bool(table),
            "positive_sections": all(
                section > 0
                for section in sections
            ),
            "positive_ampacities": all(
                ampacity > 0
                for ampacity in ampacities
            ),
            "sections_strictly_increasing": all(
                sections[index]
                < sections[index + 1]
                for index in range(
                    len(sections) - 1
                )
            ),
            "ampacities_strictly_increasing": all(
                ampacities[index]
                < ampacities[index + 1]
                for index in range(
                    len(ampacities) - 1
                )
            ),
        }

        for check_name, passed in checks.items():
            COUNTERS["structural_checks"] += 1

            if not passed:
                record_failure(
                    "TABLE_STRUCTURE",
                    check_name,
                    configuration=name,
                    table=table,
                )

        if (
            configuration[
                "conductor_material"
            ]
            == "aluminium"
            and 1.5 in table
        ):
            record_failure(
                "ALUMINIUM_DOMAIN",
                "Aluminium table contains 1.5 mm2",
                configuration=name,
            )

        supported_tables.append(
            {
                "name": name,
                "configuration": configuration,
                "table": table,
            }
        )

    print(
        json.dumps(
            {
                "total": COUNTERS[
                    "direct_configurations"
                ],
                "supported": COUNTERS[
                    "supported_configurations"
                ],
                "explicitly_unsupported": COUNTERS[
                    "unsupported_configurations"
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
    )

    return supported_tables


def audit_boundaries(
    supported_tables: list[dict[str, Any]],
) -> None:
    heading("2. TESTS DE FRONTIERES")

    for item in supported_tables:
        name = item["name"]
        table = item["table"]

        entries = list(table.items())

        for index, (
            section,
            ampacity,
        ) in enumerate(entries):
            epsilon = max(
                1e-8,
                abs(ampacity) * 1e-10,
            )

            if index == 0:
                below_demand = max(
                    0.0,
                    ampacity - epsilon,
                )
            else:
                previous_ampacity = entries[
                    index - 1
                ][1]

                below_demand = (
                    previous_ampacity
                    + ampacity
                ) / 2.0

            cases = [
                (
                    "BELOW",
                    below_demand,
                    (section, ampacity),
                ),
                (
                    "EXACT",
                    ampacity,
                    (section, ampacity),
                ),
            ]

            if index + 1 < len(entries):
                next_section, next_ampacity = (
                    entries[index + 1]
                )

                cases.append(
                    (
                        "ABOVE",
                        ampacity + epsilon,
                        (
                            next_section,
                            next_ampacity,
                        ),
                    )
                )
            else:
                cases.append(
                    (
                        "ABOVE_MAXIMUM",
                        ampacity + epsilon,
                        None,
                    )
                )

            for (
                boundary_type,
                demand,
                expected,
            ) in cases:
                COUNTERS["boundary_checks"] += 1

                try:
                    actual = actual_selection(
                        table,
                        demand,
                    )

                except Exception as exc:
                    record_failure(
                        "BOUNDARY_EXCEPTION",
                        str(exc),
                        configuration=name,
                        boundary=boundary_type,
                        demand=demand,
                    )
                    continue

                if not selections_match(
                    expected,
                    actual,
                ):
                    record_failure(
                        "BOUNDARY_SELECTION",
                        "Selector result differs from independent oracle",
                        configuration=name,
                        boundary=boundary_type,
                        demand=demand,
                        expected=expected,
                        actual=actual,
                    )

    print(
        f"Boundary checks: "
        f"{COUNTERS['boundary_checks']}"
    )


def audit_random_selection(
    supported_tables: list[dict[str, Any]],
) -> None:
    heading("3. TESTS ALEATOIRES DETERMINISTES")

    random_generator = random.Random(
        RANDOM_SEED
    )

    for case_index in range(
        RANDOM_SELECTION_CASES
    ):
        item = random_generator.choice(
            supported_tables
        )

        name = item["name"]
        table = item["table"]

        maximum_ampacity = max(
            table.values()
        )

        demand = random_generator.uniform(
            0,
            maximum_ampacity * 1.10,
        )

        expected = oracle_selection(
            table,
            demand,
        )

        COUNTERS[
            "random_selection_checks"
        ] += 1

        try:
            actual = actual_selection(
                table,
                demand,
            )

        except Exception as exc:
            record_failure(
                "RANDOM_SELECTION_EXCEPTION",
                str(exc),
                case_index=case_index,
                configuration=name,
                demand=demand,
            )
            continue

        if not selections_match(
            expected,
            actual,
        ):
            record_failure(
                "RANDOM_SELECTION",
                "Selector result differs from independent oracle",
                case_index=case_index,
                configuration=name,
                demand=demand,
                expected=expected,
                actual=actual,
            )

    print(
        f"Random selection checks: "
        f"{COUNTERS['random_selection_checks']}"
    )


def audit_adapter() -> None:
    heading("4. COHERENCE ADAPTATEUR IEC")

    adapter_cases = [
        ("method_b", False, "B"),
        ("method_c", False, "C"),
        ("perforated_tray", False, "E"),
        ("method_d", True, "D"),
        ("direct_buried", True, "D"),
    ]

    for material in (
        "copper",
        "aluminium",
    ):
        for insulation in (
            "pvc",
            "xlpe",
        ):
            for (
                installation_method,
                is_buried,
                letter,
            ) in adapter_cases:
                COUNTERS["adapter_checks"] += 1

                adapter_result = None
                direct_result = None
                adapter_error = None
                direct_error = None

                try:
                    adapter_result = normalize_table(
                        iec.get_ampacity_table(
                            conductor_material=material,
                            insulation_type=insulation,
                            cable_family="multicore",
                            installation_method=(
                                installation_method
                            ),
                        )
                    )

                except ValueError as exc:
                    adapter_error = str(exc)

                try:
                    direct_result = normalize_table(
                        schneider.schneider_ampacity_table(
                            is_buried=is_buried,
                            selection_letter=letter,
                            conductor_material=material,
                            insulation_type=insulation,
                            loaded_conductors=3,
                        )
                    )

                except ValueError as exc:
                    direct_error = str(exc)

                if (
                    adapter_error is None
                ) != (
                    direct_error is None
                ):
                    record_failure(
                        "ADAPTER_SUPPORT_MISMATCH",
                        "Adapter and direct provider disagree on support",
                        material=material,
                        insulation=insulation,
                        installation_method=installation_method,
                        adapter_error=adapter_error,
                        direct_error=direct_error,
                    )
                    continue

                if (
                    adapter_result is not None
                    and adapter_result
                    != direct_result
                ):
                    record_failure(
                        "ADAPTER_TABLE_MISMATCH",
                        "Adapter table differs from direct table",
                        material=material,
                        insulation=insulation,
                        installation_method=installation_method,
                    )

    print(
        f"Adapter checks: "
        f"{COUNTERS['adapter_checks']}"
    )


def audit_invalid_inputs() -> None:
    heading("5. ENTREES INVALIDES")

    invalid_cases = [
        {
            "conductor_material": "steel",
            "insulation_type": "xlpe",
            "cable_family": "multicore",
            "installation_method": "method_c",
        },
        {
            "conductor_material": "coper",
            "insulation_type": "xlpe",
            "cable_family": "multicore",
            "installation_method": "method_c",
        },
        {
            "conductor_material": "",
            "insulation_type": "xlpe",
            "cable_family": "multicore",
            "installation_method": "method_c",
        },
        {
            "conductor_material": "copper",
            "insulation_type": "unknown",
            "cable_family": "multicore",
            "installation_method": "method_c",
        },
        {
            "conductor_material": "copper",
            "insulation_type": "",
            "cable_family": "multicore",
            "installation_method": "method_c",
        },
        {
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "cable_family": "unknown",
            "installation_method": "method_c",
        },
        {
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "cable_family": "multicore",
            "installation_method": "unknown",
        },
        {
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "cable_family": "multicore",
            "installation_method": "",
        },
    ]

    for case in invalid_cases:
        COUNTERS["invalid_input_checks"] += 1

        try:
            result = iec.get_ampacity_table(
                **case
            )

        except ValueError:
            continue

        record_failure(
            "INVALID_INPUT_ACCEPTED",
            "Invalid adapter input returned a table",
            case=case,
            returned=result,
        )

    direct_invalid_cases = [
        {
            "is_buried": False,
            "selection_letter": "Z",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "loaded_conductors": 3,
        },
        {
            "is_buried": False,
            "selection_letter": "C",
            "conductor_material": "steel",
            "insulation_type": "xlpe",
            "loaded_conductors": 3,
        },
        {
            "is_buried": False,
            "selection_letter": "C",
            "conductor_material": "copper",
            "insulation_type": "unknown",
            "loaded_conductors": 3,
        },
        {
            "is_buried": False,
            "selection_letter": "C",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "loaded_conductors": 1,
        },
        {
            "is_buried": False,
            "selection_letter": "C",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "loaded_conductors": 4,
        },
    ]

    for case in direct_invalid_cases:
        COUNTERS["invalid_input_checks"] += 1

        try:
            result = (
                schneider.schneider_ampacity_table(
                    **case
                )
            )

        except ValueError:
            continue

        record_failure(
            "INVALID_DIRECT_INPUT_ACCEPTED",
            "Invalid direct input returned a table",
            case=case,
            returned=result,
        )

    print(
        f"Invalid-input checks: "
        f"{COUNTERS['invalid_input_checks']}"
    )


def audit_engine() -> None:
    heading("6. MOTEUR PREMIUM — 250 CAS")

    random_generator = random.Random(
        RANDOM_SEED + 1
    )

    scenarios = [
        {
            "system_type": "three_phase",
            "voltage_v": 400,
            "installation_method": "perforated_tray",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
        },
        {
            "system_type": "single_phase",
            "voltage_v": 230,
            "installation_method": "wall",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
        },
        {
            "system_type": "three_phase",
            "voltage_v": 400,
            "installation_method": "direct_buried",
            "conductor_material": "aluminium",
            "insulation_type": "xlpe",
        },
    ]

    for case_index in range(
        RANDOM_ENGINE_CASES
    ):
        scenario = random_generator.choice(
            scenarios
        )

        current = random_generator.uniform(
            5,
            500,
        )

        length = random_generator.uniform(
            1,
            200,
        )

        future_margin = random_generator.uniform(
            0,
            30,
        )

        grouped_circuits = random_generator.randint(
            1,
            4,
        )

        ambient_temperature = random_generator.choice(
            [20, 25, 30, 35, 40, 45]
        )

        kwargs = {
            "input_mode": "current",
            "current_a": current,
            "voltage_v": scenario["voltage_v"],
            "power_factor": 0.9,
            "system_type": scenario["system_type"],
            "current_type": "AC",
            "conductor_material": scenario[
                "conductor_material"
            ],
            "insulation_type": scenario[
                "insulation_type"
            ],
            "installation_method": scenario[
                "installation_method"
            ],
            "ambient_temperature_c": (
                ambient_temperature
            ),
            "grouped_circuits": grouped_circuits,
            "cable_length_m": length,
            "max_voltage_drop_percent": 5,
            "fault_current_ka": 0.5,
            "fault_duration_s": 1,
            "future_margin_percent": future_margin,
            "parallel_cables": 2,
        }

        COUNTERS["engine_checks"] += 1

        try:
            result = (
                engine.run_premium_cable_sizing(
                    **kwargs
                )
            )

        except ValueError as exc:
            # Une combinaison réellement non couverte
            # est acceptable uniquement avec une erreur
            # explicite.
            if "UNSUPPORTED" not in str(exc):
                record_failure(
                    "ENGINE_VALUE_ERROR",
                    str(exc),
                    case_index=case_index,
                    kwargs=kwargs,
                )

            continue

        except Exception as exc:
            record_failure(
                "ENGINE_EXCEPTION",
                f"{type(exc).__name__}: {exc}",
                case_index=case_index,
                kwargs=kwargs,
                traceback=traceback.format_exc(),
            )
            continue

        if not isinstance(result, dict):
            record_failure(
                "ENGINE_RESULT_TYPE",
                "Engine result is not a dictionary",
                case_index=case_index,
                result_type=type(result).__name__,
            )
            continue

        available_sections = find_key(
            result,
            "ampacity_table_available_sections_mm2",
        )

        loaded_conductors = find_key(
            result,
            "ampacity_table_loaded_conductors",
        )

        selection_letter = find_key(
            result,
            "ampacity_table_selection_letter",
        )

        is_buried = find_key(
            result,
            "ampacity_table_is_buried",
        )

        selected = result.get(
            "selected_cable"
        )

        if available_sections is None:
            record_failure(
                "ENGINE_TRACEABILITY",
                "Available sections are missing",
                case_index=case_index,
            )
            continue

        expected_loaded = (
            2
            if scenario["system_type"]
            == "single_phase"
            else 3
        )

        if loaded_conductors != expected_loaded:
            record_failure(
                "ENGINE_LOADED_CONDUCTORS",
                "Unexpected loaded conductor count",
                case_index=case_index,
                expected=expected_loaded,
                actual=loaded_conductors,
                kwargs=kwargs,
            )

        if selected is None:
            continue

        if not isinstance(selected, dict):
            record_failure(
                "ENGINE_SELECTED_TYPE",
                "selected_cable is not a dictionary",
                case_index=case_index,
            )
            continue

        selected_section = float(
            selected["section_mm2"]
        )

        if selected_section not in [
            float(value)
            for value in available_sections
        ]:
            record_failure(
                "ENGINE_SECTION_OUTSIDE_TABLE",
                "Selected section is not in active table",
                case_index=case_index,
                selected_section=selected_section,
                available_sections=available_sections,
            )
            continue

        try:
            direct_table = normalize_table(
                schneider.schneider_ampacity_table(
                    is_buried=bool(is_buried),
                    selection_letter=selection_letter,
                    conductor_material=scenario[
                        "conductor_material"
                    ],
                    insulation_type=scenario[
                        "insulation_type"
                    ],
                    loaded_conductors=(
                        loaded_conductors
                    ),
                )
            )

        except Exception as exc:
            record_failure(
                "ENGINE_DIRECT_TABLE",
                str(exc),
                case_index=case_index,
                kwargs=kwargs,
            )
            continue

        expected_base_ampacity = (
            direct_table.get(
                selected_section
            )
        )

        actual_base_ampacity = float(
            selected["base_ampacity_a"]
        )

        if expected_base_ampacity is None:
            record_failure(
                "ENGINE_MISSING_SELECTED_SECTION",
                "Selected section is absent from direct table",
                case_index=case_index,
                selected_section=selected_section,
            )

        elif actual_base_ampacity != float(
            expected_base_ampacity
        ):
            record_failure(
                "ENGINE_BASE_AMPACITY_MISMATCH",
                "Engine ampacity differs from direct table",
                case_index=case_index,
                selected_section=selected_section,
                expected=expected_base_ampacity,
                actual=actual_base_ampacity,
            )

    print(
        f"Engine checks: "
        f"{COUNTERS['engine_checks']}"
    )


def main() -> int:
    heading("AUDIT EXHAUSTIF AMPACITY V1")

    print(f"Python                 : {sys.version}")
    print(f"Random seed            : {RANDOM_SEED}")
    print(
        f"Random selection cases : "
        f"{RANDOM_SELECTION_CASES}"
    )
    print(
        f"Random engine cases    : "
        f"{RANDOM_ENGINE_CASES}"
    )
    print(
        "Selector signature     : "
        f"{inspect.signature(schneider.select_section_from_table)}"
    )

    supported_tables = audit_direct_tables()

    if not supported_tables:
        record_failure(
            "GLOBAL",
            "No supported ampacity table found",
        )
    else:
        audit_boundaries(
            supported_tables
        )

        audit_random_selection(
            supported_tables
        )

    audit_adapter()
    audit_invalid_inputs()
    audit_engine()

    heading("SYNTHESE")

    summary = {
        **COUNTERS,
        "failure_count": len(FAILURES),
        "failure_samples": FAILURES[:30],
    }

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
            default=str,
        )
    )

    print()

    if FAILURES:
        print(
            "STATUT GLOBAL : FAIL"
        )
        return 1

    print(
        "STATUT GLOBAL : PASS"
    )

    print(
        "La logique de sélection a passé les "
        "contrôles structurels, de frontières, "
        "aléatoires et d'intégration définis."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
