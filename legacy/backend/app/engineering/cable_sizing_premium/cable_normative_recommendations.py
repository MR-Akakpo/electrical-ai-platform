from __future__ import annotations

from typing import Any


CableRecommendation = dict[str, Any]


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        dumped = value.model_dump()
        return dumped if isinstance(dumped, dict) else {}
    if hasattr(value, "dict"):
        dumped = value.dict()
        return dumped if isinstance(dumped, dict) else {}
    return {}


def _pick(*sources: dict[str, Any], key: str, default: Any = None) -> Any:
    for source in sources:
        if key in source and source[key] is not None:
            return source[key]
    return default


def _text(value: Any) -> str:
    return str(value or "").strip().lower()


def _number(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _recommendation(
    *,
    reference: str,
    context: str,
    recommendation: str,
    checks: list[str],
    severity: str = "info",
    requires_action: bool = False,
    applicability: str = "APPLICABLE",
) -> CableRecommendation:
    return {
        "scope": "cable_sizing",
        "reference": reference,
        "context": context,
        "applicability": applicability,
        "recommendation": recommendation,
        "checks": checks,
        "severity": severity,
        "requires_action": requires_action,
    }


def build_cable_normative_recommendations(
    input_parameters: dict[str, Any] | None = None,
    result: dict[str, Any] | None = None,
    **extra: Any,
) -> list[CableRecommendation]:
    """Build cable-focused normative recommendations.

    Compatible calls:
    - build_cable_normative_recommendations(input_parameters)
    - build_cable_normative_recommendations(input_parameters, result)
    - build_cable_normative_recommendations(result={...}, input_parameters={...})

    The page remains a cable-sizing page. Protection references are not promoted as
    page references; they only appear as cable-protection constraints when the
    returned sizing context requires them.
    """
    inputs = _as_dict(input_parameters)
    output = _as_dict(result)
    selected = _as_dict(output.get("selected_cable"))
    engine_inputs = _as_dict(output.get("input_parameters"))

    if not inputs and engine_inputs:
        inputs = engine_inputs
    if extra:
        inputs = {**inputs, **extra}

    recommendations: list[CableRecommendation] = []

    installation_method = _text(_pick(inputs, selected, key="installation_method"))
    current_type = _text(_pick(inputs, selected, key="current_type", default="AC"))
    insulation_type = _text(_pick(inputs, selected, key="insulation_type"))
    conductor_material = _text(_pick(inputs, selected, key="conductor_material"))
    max_voltage_drop = _number(_pick(inputs, selected, key="max_voltage_drop_percent"))
    voltage_drop = _number(_pick(selected, output, key="voltage_drop_percent"))
    fault_current_ka = _number(_pick(inputs, selected, key="fault_current_ka"))
    fault_duration_s = _number(_pick(inputs, selected, key="fault_duration_s"))
    effective_fault_duration_s = _number(_pick(selected, key="effective_fault_duration_s"))
    ampacity_margin = _number(_pick(selected, output, key="ampacity_margin_percent"))
    harmonic_mode = _text(_pick(inputs, output, key="harmonic_data_mode"))
    thdi = _number(_pick(inputs, output, selected, key="thdi_percent"))
    neutral_oversizing = _number(_pick(inputs, selected, key="neutral_oversizing_percent"))

    recommendations.append(
        _recommendation(
            reference="IEC 60364-5-52 / NF C 15-100",
            context="Dimensionnement du câble BT",
            recommendation=(
                "Vérifier que la section retenue reste cohérente avec le mode de pose, "
                "la nature du conducteur, l’isolant, la température, le groupement, "
                "le nombre de câbles en parallèle et les conditions réelles d’installation."
            ),
            checks=[
                "Section du conducteur",
                "Mode de pose",
                "Facteurs de correction",
                "Capacité admissible corrigée Iz",
                "Compatibilité Ib ≤ Iz corrigé",
            ],
            severity="info",
            requires_action=False,
        )
    )

    voltage_checks = ["Chute de tension calculée", "Seuil projet de chute de tension"]
    voltage_requires_action = False
    voltage_severity = "info"
    if voltage_drop is not None and max_voltage_drop is not None and voltage_drop > max_voltage_drop:
        voltage_requires_action = True
        voltage_severity = "warning"
        voltage_reco = (
            "La chute de tension calculée dépasse la limite retenue. Augmenter la section, "
            "réduire la longueur, revoir le mode d’alimentation ou ajuster le critère projet."
        )
    else:
        voltage_reco = (
            "Contrôler que la chute de tension reste inférieure à la limite retenue pour "
            "l’usage du circuit et les contraintes d’exploitation."
        )

    recommendations.append(
        _recommendation(
            reference="IEC 60364-5-52 / NF C 15-100",
            context="Chute de tension du câble",
            recommendation=voltage_reco,
            checks=voltage_checks,
            severity=voltage_severity,
            requires_action=voltage_requires_action,
        )
    )

    thermal_requires_action = False
    thermal_severity = "info"
    if ampacity_margin is not None and ampacity_margin < 0:
        thermal_requires_action = True
        thermal_severity = "critical"
        thermal_reco = (
            "La capacité admissible corrigée est inférieure au courant retenu. Revoir la section, "
            "le groupement, la température, le mode de pose ou le nombre de câbles en parallèle."
        )
    elif ampacity_margin is not None and ampacity_margin < 10:
        thermal_requires_action = True
        thermal_severity = "warning"
        thermal_reco = (
            "La marge thermique est faible. Vérifier la réserve d’exploitation et les conditions "
            "réelles avant validation de la section."
        )
    else:
        thermal_reco = (
            "Confirmer que la marge thermique affichée reste acceptable pour le régime permanent "
            "et les conditions d’installation déclarées."
        )

    recommendations.append(
        _recommendation(
            reference="IEC 60364-5-52 / NF C 15-100",
            context="Capacité admissible du câble",
            recommendation=thermal_reco,
            checks=["Ib retenu", "Iz corrigé", "Marge thermique", "Conditions d’installation"],
            severity=thermal_severity,
            requires_action=thermal_requires_action,
        )
    )

    if fault_current_ka is not None or fault_duration_s is not None or effective_fault_duration_s is not None:
        duration_available = fault_duration_s is not None or effective_fault_duration_s is not None
        recommendations.append(
            _recommendation(
                reference="NF C 15-100 / principes IEC 60364",
                context="Tenue thermique du câble au court-circuit",
                recommendation=(
                    "Vérifier que l’énergie de court-circuit supportée par le câble reste compatible "
                    "avec l’Icc retenue et la durée de coupure applicable. La protection est prise "
                    "en compte uniquement comme contrainte de tenue du câble."
                    if duration_available
                    else "La tenue thermique au court-circuit ne peut pas être finalisée sans durée "
                    "de coupure fiable issue d’un réglage, d’une courbe ou d’une donnée constructeur."
                ),
                checks=["Icc retenue", "Durée de coupure", "Section", "Matériau conducteur", "Isolant"],
                severity="info" if duration_available else "warning",
                requires_action=not duration_available,
            )
        )

    if harmonic_mode in {"measured", "engine_estimate", "estimated"} or (thdi is not None and thdi > 0) or (neutral_oversizing is not None and neutral_oversizing > 0):
        recommendations.append(
            _recommendation(
                reference="IEC 60364-5-52 / NF C 15-100",
                context="Câble en présence d’harmoniques",
                recommendation=(
                    "Prendre en compte le courant harmonique, le neutre éventuellement chargé, "
                    "l’échauffement additionnel et les éventuelles majorations de section."
                ),
                checks=["THDi", "Neutre chargé", "Surdimensionnement neutre", "Échauffement câble"],
                severity="info",
                requires_action=False,
            )
        )

    if current_type == "dc":
        recommendations.append(
            _recommendation(
                reference="IEC 60364-5-52 / NF C 15-100",
                context="Câble en courant continu",
                recommendation=(
                    "Vérifier la polarité, la chute de tension en courant continu, le mode de pose "
                    "et la compatibilité thermique des conducteurs dans les conditions déclarées."
                ),
                checks=["Polarité", "Chute de tension DC", "Iz corrigé", "Conditions de pose"],
                severity="info",
                requires_action=False,
            )
        )

    if installation_method or insulation_type or conductor_material:
        recommendations.append(
            _recommendation(
                reference="IEC 60364-5-52 / NF C 15-100",
                context="Données d’installation déclarées",
                recommendation=(
                    "Conserver la traçabilité des hypothèses de pose, d’isolant, de conducteur et "
                    "d’environnement utilisées pour justifier la section retenue."
                ),
                checks=["Mode de pose", "Isolant", "Matériau", "Température", "Groupement"],
                severity="info",
                requires_action=False,
            )
        )

    return recommendations
