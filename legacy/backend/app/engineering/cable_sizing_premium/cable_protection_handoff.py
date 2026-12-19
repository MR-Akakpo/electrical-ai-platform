from __future__ import annotations

from typing import Any


def _get(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def build_cable_protection_handoff(result: Any) -> dict[str, Any]:
    """Return a lightweight handoff from cable sizing to protection verification.

    This object is intentionally non-blocking for cable sizing. Protection checks
    remain available in the dedicated protection workflow.
    """
    if not isinstance(result, dict):
        return {
            "scope": "cable_to_protection_handoff",
            "status": "TO_COMPLETE_IN_PROTECTION_TAB",
            "blocking_for_cable_sizing": False,
            "message": "Protection à vérifier dans l’onglet Protection.",
            "available_cable_data": {},
            "next_checks": [
                "Icc minimale en bout de circuit",
                "Déclenchement sur défaut minimal",
                "Pouvoir de coupure",
                "Coordination câble/protection",
            ],
        }

    selected = result.get("selected_cable")
    if not isinstance(selected, dict):
        selected = {}

    input_parameters = result.get("input_parameters")
    if not isinstance(input_parameters, dict):
        input_parameters = {}

    available_cable_data = {
        "section_mm2": _get(selected, "section_mm2", "section"),
        "parallel_count": _get(selected, "parallel_count", "parallel_cables"),
        "required_current_a": _get(selected, "required_current_a", "design_current_a", "ib_a"),
        "corrected_ampacity_total_a": _get(selected, "corrected_ampacity_total_a", "iz_corrected_a", "ampacity_a"),
        "ampacity_margin_percent": _get(selected, "ampacity_margin_percent", "thermal_margin_percent"),
        "voltage_drop_percent": _get(selected, "voltage_drop_percent"),
        "fault_current_ka": _get(selected, "thermal_fault_current_ka", "fault_current_ka") or input_parameters.get("fault_current_ka"),
        "fault_current_min_ka": _get(selected, "fault_current_min_ka", "icc_min_end_ka") or input_parameters.get("fault_current_min_ka"),
        "effective_fault_duration_s": _get(selected, "effective_fault_duration_s", "fault_duration_s") or input_parameters.get("fault_duration_s"),
    }

    missing_for_protection = []
    if available_cable_data.get("fault_current_min_ka") is None:
        missing_for_protection.append("Icc minimale en bout de circuit")
    if available_cable_data.get("effective_fault_duration_s") is None:
        missing_for_protection.append("Durée de coupure / réglage de déclenchement")

    return {
        "scope": "cable_to_protection_handoff",
        "status": "TO_COMPLETE_IN_PROTECTION_TAB" if missing_for_protection else "READY_FOR_PROTECTION_REVIEW",
        "blocking_for_cable_sizing": False,
        "message": "Le dimensionnement câble reste exploitable. La validation complète de la protection est à finaliser dans l’onglet Protection.",
        "available_cable_data": available_cable_data,
        "missing_for_protection": missing_for_protection,
        "next_checks": [
            "Icc minimale en bout de circuit",
            "Déclenchement sur défaut minimal",
            "Pouvoir de coupure",
            "Coordination câble/protection",
        ],
    }
