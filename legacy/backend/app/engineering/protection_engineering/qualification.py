from __future__ import annotations

from typing import Any


CONTRACT_VERSION = "PROTECTION_ENGINEERING_QUALIFICATION_V1"

CATEGORY_DEFINITIONS: tuple[tuple[str, str, str], ...] = (
    ("overload", "Surcharge et calibre", "CORE"),
    ("breaking_capacity", "Pouvoir de coupure", "CORE"),
    (
        "magnetic_or_short_time_trip",
        "Coupure sur Icc minimal",
        "CORE",
    ),
    (
        "trip_unit_settings",
        "Réglages du déclencheur",
        "EVIDENCE",
    ),
    ("earth_fault", "Défaut à la terre", "CORE"),
    (
        "residual_current",
        "Protection différentielle",
        "EVIDENCE",
    ),
    (
        "neutral_harmonics",
        "Neutre et harmoniques",
        "CONTEXT",
    ),
    (
        "source_behaviour",
        "Comportement de la source",
        "CORE",
    ),
    (
        "voltage_frequency_scope",
        "Domaine tension et fréquence",
        "CONTEXT",
    ),
    (
        "service_context",
        "Contexte d’exploitation",
        "CONTEXT",
    ),
    ("dc_application", "Application courant continu", "CORE"),
    (
        "motor_coordination",
        "Coordination du départ moteur",
        "EVIDENCE",
    ),
    (
        "transformer_protection",
        "Protection du transformateur",
        "EVIDENCE",
    ),
    (
        "generator_protection",
        "Protection sur groupe électrogène",
        "EVIDENCE",
    ),
    (
        "power_electronic_source",
        "Protection sur source électronique",
        "EVIDENCE",
    ),
    (
        "selectivity_and_backup",
        "Sélectivité et filiation",
        "EVIDENCE",
    ),
)

VERIFIED_STATUSES = {
    "VERIFIED",
    "REFERENCE_FAULT_PROOF_AVAILABLE",
    "STANDARD_SOURCE_MODEL",
    "WITHIN_MODELED_LV_SCOPE",
    "STANDARD_SERVICE_CONTEXT",
    "DC_APPLICATION_DATA_AVAILABLE",
    "NO_SPECIAL_NEUTRAL_ALERT_FROM_THDI",
    "NO_NEUTRAL_DECLARED",
}

NON_COMPLIANT_STATUSES = {
    "NON_COMPLIANT",
    "MAGNETIC_TRIP_NOT_GUARANTEED",
    "BACKUP_CASCADING_LIMIT_BELOW_INSTALLATION_FAULT_LEVEL",
}

NOT_APPLICABLE_STATUSES = {
    "NOT_APPLICABLE",
}

STATUS_TITLES = {
    "VERIFIED": "Qualification démontrée",
    "NON_COMPLIANT": "Non-conformité détectée",
    "INSUFFICIENT_DATA": "Compléments à renseigner",
    "MANUFACTURER_DATA_REQUIRED": (
        "Preuves constructeur requises"
    ),
    "ENGINEERING_REVIEW_REQUIRED": (
        "Revue d’ingénierie requise"
    ),
    "NOT_VERIFIED": "Qualification non démontrée",
    "OUT_OF_SCOPE": "Hors domaine de validation",
}


def _status(value: Any) -> str:
    return str(value or "NOT_ASSESSED").strip().upper()


def _declared_evidence_requires_review(
    value: Any,
) -> bool:
    status = _status(value)
    return (
        "FROM_DECLARED" in status
        or (
            "DECLARED" in status
            and "REVIEW_REQUIRED" in status
        )
    )


def _as_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []

    return [
        str(item).strip()
        for item in value
        if str(item).strip()
    ]


def _deduplicate(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def _has_false_check(value: Any) -> bool:
    if isinstance(value, dict):
        for key, item in value.items():
            if (
                isinstance(item, bool)
                and item is False
                and key
                not in {
                    "not_applicable",
                    "manufacturer_data_required",
                    "selectivity_not_claimed",
                    "backup_cascading_not_claimed",
                }
            ):
                return True

            if isinstance(item, (dict, list)):
                if _has_false_check(item):
                    return True

    if isinstance(value, list):
        return any(
            _has_false_check(item)
            for item in value
        )

    return False


def _assessment_status(
    code: str,
    assessment: dict[str, Any],
) -> str:
    if code == "overload":
        checks = (
            assessment.get("ib_le_in_le_iz"),
            assessment.get("i2_le_1_45_iz"),
        )

        if any(value is False for value in checks):
            return "NON_COMPLIANT"

        if (
            assessment.get("ib_le_in_le_iz") is True
            and assessment.get("i2_le_1_45_iz")
            in {True, None}
        ):
            return "VERIFIED"

    if code == "breaking_capacity":
        compliant = assessment.get("compliant")

        if compliant is False:
            return "NON_COMPLIANT"

        if compliant is True:
            return "VERIFIED"

        return "MANUFACTURER_DATA_REQUIRED"

    raw_status = _status(assessment.get("status"))

    failed_checks = _as_list(
        assessment.get("failed_checks")
    )

    if (
        raw_status in NON_COMPLIANT_STATUSES
        or failed_checks
        or _has_false_check(
            {
                key: value
                for key, value in assessment.items()
                if key.endswith("_ok")
                or key.endswith("_compliant")
            }
        )
    ):
        return "NON_COMPLIANT"

    if _declared_evidence_requires_review(
        raw_status
    ):
        return "ENGINEERING_REVIEW_REQUIRED"

    if raw_status in VERIFIED_STATUSES:
        return "VERIFIED"

    if raw_status in NOT_APPLICABLE_STATUSES:
        return "NOT_APPLICABLE"

    if raw_status in {
        "OUT_OF_MODELED_LV_SCOPE",
        "OUT_OF_SCOPE",
    }:
        return "OUT_OF_SCOPE"

    if raw_status == "INSUFFICIENT_DATA":
        return "INSUFFICIENT_DATA"

    if (
        "MANUFACTURER" in raw_status
        or "TABLE_REQUIRED" in raw_status
        or "TCC_REQUIRED" in raw_status
        or "COORDINATION_TABLE_REQUIRED" in raw_status
    ):
        return "MANUFACTURER_DATA_REQUIRED"

    if raw_status in {
        "NOT_ASSESSED",
        "NOT_VERIFIED",
        "PRELIMINARY_CONSTRAINTS_ONLY",
        "ENGINEERING_REVIEW_REQUIRED",
        "RCD_REQUIRED_OR_EQUIVALENT_FAULT_PROTECTION",
        "INSULATION_MONITORING_AND_SECOND_FAULT_STUDY_REQUIRED",
        "DC_GROUND_FAULT_STUDY_REQUIRED",
        "DEDICATED_DC_EARTH_FAULT_PROTECTION_REQUIRED",
        "HARMONIC_NEUTRAL_REVIEW_REQUIRED",
        "HIGH_TRIPLEN_HARMONIC_REVIEW_REQUIRED",
        "SOURCE_ENVELOPE_REQUIRED",
        "MULTIPLE_SOURCE_CONTRIBUTION_STUDY_REQUIRED",
    }:
        return "ENGINEERING_REVIEW_REQUIRED"

    return "NOT_VERIFIED"


def _severity(status: str) -> str:
    if status == "NON_COMPLIANT":
        return "CRITICAL"

    if status in {
        "INSUFFICIENT_DATA",
        "OUT_OF_SCOPE",
    }:
        return "HIGH"

    if status in {
        "MANUFACTURER_DATA_REQUIRED",
        "ENGINEERING_REVIEW_REQUIRED",
        "NOT_VERIFIED",
    }:
        return "WARNING"

    if status == "VERIFIED":
        return "OK"

    return "INFO"


def _category_message(
    title: str,
    status: str,
    raw_status: str,
) -> str:
    if status == "VERIFIED":
        return (
            f"{title} : vérification démontrée par calcul "
            "ou par une preuve qualifiée."
        )

    if status == "NON_COMPLIANT":
        return (
            f"{title} : au moins une condition de sécurité "
            "ou de coordination est non conforme."
        )

    if status == "MANUFACTURER_DATA_REQUIRED":
        return (
            f"{title} : une référence, une courbe ou une "
            "table constructeur exacte reste nécessaire."
        )

    if status == "INSUFFICIENT_DATA":
        return (
            f"{title} : les données disponibles ne permettent "
            "pas une vérification technique."
        )

    if status == "OUT_OF_SCOPE":
        return (
            f"{title} : le cas déclaré dépasse le domaine "
            "actuellement modélisé."
        )

    if status == "NOT_APPLICABLE":
        return f"{title} : non applicable au cas étudié."

    if _declared_evidence_requires_review(
        raw_status
    ):
        return (
            f"{title} : cohérence interne établie, mais "
            "la preuve constructeur déclarée reste à "
            "authentifier par une revue d’ingénierie."
        )

    return (
        f"{title} : revue nécessaire "
        f"({raw_status.replace('_', ' ').lower()})."
    )


def _build_category(
    *,
    code: str,
    title: str,
    group: str,
    assessment: Any,
) -> dict[str, Any]:
    payload = (
        dict(assessment)
        if isinstance(assessment, dict)
        else {}
    )

    raw_status = _status(payload.get("status"))
    status = _assessment_status(code, payload)
    missing_data = _deduplicate(
        _as_list(payload.get("missing_data"))
    )
    failed_checks = _deduplicate(
        _as_list(payload.get("failed_checks"))
    )

    return {
        "code": code,
        "title": title,
        "group": group,
        "status": status,
        "raw_status": raw_status,
        "severity": _severity(status),
        "applicable": status != "NOT_APPLICABLE",
        "verified": status == "VERIFIED",
        "blocking_for_final_validation": status
        not in {
            "VERIFIED",
            "NOT_APPLICABLE",
        },
        "message": _category_message(
            title,
            status,
            raw_status,
        ),
        "missing_data": missing_data,
        "failed_checks": failed_checks,
    }


def _required_actions(
    categories: list[dict[str, Any]],
    global_missing_data: list[str],
) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []

    for category in categories:
        status = category["status"]

        if status in {
            "VERIFIED",
            "NOT_APPLICABLE",
        }:
            continue

        if status == "NON_COMPLIANT":
            actions.append(
                {
                    "code": (
                        "CORRECT_"
                        + str(category["code"]).upper()
                    ),
                    "category": category["code"],
                    "priority": "CRITICAL",
                    "blocking": True,
                    "label": (
                        "Corriger la non-conformité : "
                        + category["title"]
                    ),
                }
            )

        for field in category["missing_data"]:
            actions.append(
                {
                    "code": (
                        "PROVIDE_"
                        + field.upper()
                        .replace(" ", "_")
                        .replace("-", "_")
                    ),
                    "category": category["code"],
                    "priority": (
                        "HIGH"
                        if category["group"] == "CORE"
                        else "MEDIUM"
                    ),
                    "blocking": True,
                    "label": (
                        f"Renseigner {field} pour "
                        f"{category['title'].lower()}."
                    ),
                }
            )

        if (
            not category["missing_data"]
            and status
            in {
                "MANUFACTURER_DATA_REQUIRED",
                "ENGINEERING_REVIEW_REQUIRED",
                "NOT_VERIFIED",
                "OUT_OF_SCOPE",
                "INSUFFICIENT_DATA",
            }
        ):
            actions.append(
                {
                    "code": (
                        "REVIEW_"
                        + str(category["code"]).upper()
                    ),
                    "category": category["code"],
                    "priority": (
                        "HIGH"
                        if category["group"] == "CORE"
                        else "MEDIUM"
                    ),
                    "blocking": True,
                    "label": (
                        "Compléter la revue : "
                        + category["title"]
                    ),
                }
            )

    category_missing = {
        field
        for category in categories
        for field in category["missing_data"]
    }

    for field in global_missing_data:
        if field in category_missing:
            continue

        actions.append(
            {
                "code": (
                    "PROVIDE_"
                    + field.upper()
                    .replace(" ", "_")
                    .replace("-", "_")
                ),
                "category": "global",
                "priority": "HIGH",
                "blocking": True,
                "label": f"Renseigner la donnée requise : {field}.",
            }
        )

    unique: dict[str, dict[str, Any]] = {}

    for action in actions:
        key = (
            str(action["code"])
            + "::"
            + str(action["category"])
        )
        unique.setdefault(key, action)

    return list(unique.values())


def build_protection_engineering_qualification(
    analysis: dict[str, Any],
) -> dict[str, Any]:
    functional = analysis.get(
        "functional_assessments"
    )

    if not isinstance(functional, dict):
        functional = {}

    synthetic = dict(functional)
    synthetic["overload"] = analysis.get(
        "overload_check"
    ) or {}
    synthetic["breaking_capacity"] = analysis.get(
        "breaking_capacity_check"
    ) or {}

    categories = [
        _build_category(
            code=code,
            title=title,
            group=group,
            assessment=synthetic.get(code),
        )
        for code, title, group in CATEGORY_DEFINITIONS
    ]

    applicable = [
        category
        for category in categories
        if category["applicable"]
    ]
    verified = [
        category
        for category in applicable
        if category["verified"]
    ]
    critical = [
        category
        for category in applicable
        if category["status"] == "NON_COMPLIANT"
    ]
    pending = [
        category
        for category in applicable
        if category["status"]
        not in {
            "VERIFIED",
            "NON_COMPLIANT",
        }
    ]

    global_missing_data = _deduplicate(
        _as_list(analysis.get("missing_data"))
    )

    actions = _required_actions(
        categories,
        global_missing_data,
    )

    decision = analysis.get("decision")
    if not isinstance(decision, dict):
        decision = {}

    decision_status = _status(
        decision.get("status")
        or analysis.get("overall_status")
    )

    if critical:
        status = "NON_COMPLIANT"
    elif decision_status == "INSUFFICIENT_DATA":
        status = "INSUFFICIENT_DATA"
    elif decision_status in {
        "OUT_OF_SCOPE",
        "NOT_VERIFIED",
    }:
        status = decision_status
    elif any(
        category["status"]
        == "MANUFACTURER_DATA_REQUIRED"
        for category in pending
    ):
        status = "MANUFACTURER_DATA_REQUIRED"
    elif pending:
        status = "ENGINEERING_REVIEW_REQUIRED"
    elif decision_status == "VERIFIED":
        status = "VERIFIED"
    else:
        status = "ENGINEERING_REVIEW_REQUIRED"

    applicable_count = len(applicable)
    verified_count = len(verified)
    completeness_percent = (
        0
        if applicable_count == 0
        else round(
            verified_count
            / applicable_count
            * 100
        )
    )

    selected_device = analysis.get(
        "selected_device"
    )
    if not isinstance(selected_device, dict):
        selected_device = {}

    traceability = analysis.get("traceability")
    if not isinstance(traceability, dict):
        traceability = {}

    fault_currents = analysis.get("fault_currents")
    if not isinstance(fault_currents, dict):
        fault_currents = {}

    min_fault_source = str(
        fault_currents.get(
            "fault_current_min_source"
        )
        or ""
    ).strip()

    evidence_status = {
        "fault_current_min_available": (
            fault_currents.get(
                "fault_current_min_ka"
            )
            is not None
        ),
        "fault_current_min_provenance_available": (
            bool(min_fault_source)
            and min_fault_source.upper()
            not in {
                "UNSPECIFIED",
                "NONE",
            }
        ),
        "exact_device_reference_available": bool(
            str(
                selected_device.get(
                    "manufacturer_product_reference"
                )
                or ""
            ).strip()
        ),
        "trip_unit_evidence_verified": any(
            category["code"]
            == "trip_unit_settings"
            and category["status"] == "VERIFIED"
            for category in categories
        ),
        "coordination_evidence_verified": any(
            category["code"]
            == "selectivity_and_backup"
            and category["status"] == "VERIFIED"
            for category in categories
        ),
    }

    calculation_allowed = (
        status != "INSUFFICIENT_DATA"
    )
    report_allowed = (
        status != "INSUFFICIENT_DATA"
    )
    final_validation_allowed = (
        status == "VERIFIED"
        and bool(decision.get("is_final"))
        and decision.get("is_compliant") is True
        and not pending
        and not critical
    )

    title = STATUS_TITLES.get(
        status,
        "Revue d’ingénierie requise",
    )

    if final_validation_allowed:
        summary = (
            "Toutes les fonctions applicables sont démontrées "
            "et la décision finale est positive."
        )
    elif critical:
        summary = (
            f"{len(critical)} non-conformité(s) bloquante(s) "
            "doivent être corrigées avant toute validation."
        )
    elif pending:
        summary = (
            f"{len(pending)} fonction(s) restent à démontrer "
            "par calcul, réglage ou preuve constructeur."
        )
    else:
        summary = (
            "La qualification reste non finale avec les "
            "éléments actuellement disponibles."
        )

    return {
        "contract_version": CONTRACT_VERSION,
        "status": status,
        "title": title,
        "summary": summary,
        "calculation_allowed": calculation_allowed,
        "report_allowed": report_allowed,
        "final_validation_allowed": (
            final_validation_allowed
        ),
        "decision_is_final": bool(
            decision.get("is_final")
        ),
        "decision_is_compliant": (
            decision.get("is_compliant")
        ),
        "applicable_function_count": applicable_count,
        "verified_function_count": verified_count,
        "pending_function_count": len(pending),
        "critical_issue_count": len(critical),
        "blocking_action_count": sum(
            1
            for action in actions
            if action["blocking"]
        ),
        "evidence_completeness_percent": (
            completeness_percent
        ),
        "categories": categories,
        "required_actions": actions,
        "evidence_status": evidence_status,
        "traceability": {
            "engine_version": traceability.get(
                "engine_version"
            ),
            "protection_contract_version": (
                traceability.get(
                    "contract_version"
                )
            ),
            "qualification_contract_version": (
                CONTRACT_VERSION
            ),
            "decision_policy": (
                "Fail-closed: aucune validation positive "
                "si une fonction applicable, une preuve "
                "constructeur ou une donnée de défaut "
                "obligatoire reste non démontrée."
            ),
        },
    }
