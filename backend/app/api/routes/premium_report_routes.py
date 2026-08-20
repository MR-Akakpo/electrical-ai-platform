# -*- coding: utf-8 -*-
from __future__ import annotations

import base64
import binascii
import io
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

router = APIRouter(prefix="/premium-report", tags=["Premium Reports"])

H110ZZI_V1K_MARKER = "H1.10ZZI_V1K_PDF_REPORT_INTERNATIONAL_BE_REVIEW_FIXES"


@router.get("/health")
def premium_report_health() -> dict[str, str]:
    return {"status": "ok", "module": "premium-report", "marker": H110ZZI_V1K_MARKER}


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _clean(value: Any, default: str = "-") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def _num(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _fmt(value: Any, unit: str = "", decimals: int = 2) -> str:
    n = _num(value)
    if n is None:
        return "-"
    if abs(n - round(n)) < 1e-9:
        text = str(int(round(n)))
    else:
        text = (f"{n:.{decimals}f}").rstrip("0").rstrip(".")
    return f"{text} {unit}".strip()


def _first(*values: Any) -> Any:
    for value in values:
        if value not in (None, "", [], {}):
            return value
    return None


def _dig(source: Any, path: str) -> Any:
    current = source
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def _first_path(source: dict[str, Any], paths: list[str]) -> Any:
    for path in paths:
        value = _dig(source, path)
        if value not in (None, "", [], {}):
            return value
    return None


def _safe_filename(value: Any) -> str:
    text = _clean(value, "rapport_dimensionnement_cable")
    text = re.sub(r"[^A-Za-z0-9_.-]+", "_", text).strip("._-")
    return (text or "rapport_dimensionnement_cable")[:90]


def _language(payload: dict[str, Any], metadata: dict[str, Any]) -> str:
    raw = _first(metadata.get("report_language"), metadata.get("language"), payload.get("language"), payload.get("report_language"), "fr")
    text = str(raw).lower()
    return "en" if text.startswith("en") or "english" in text else "fr"


def _t(lang: str, fr: str, en: str) -> str:
    return en if lang == "en" else fr


VALUE_LABELS = {
    "fr": {
        "AC": "AC", "DC": "DC", "three_phase": "Triphasé", "single_phase": "Monophasé",
        "kva": "Puissance apparente (kVA)", "kw": "Puissance active (kW)", "current": "Courant direct (A)",
        "copper": "Cuivre", "cu": "Cuivre", "aluminum": "Aluminium", "alu": "Aluminium",
        "xlpe": "XLPE", "pvc": "PVC", "perforated_tray": "Chemin de câbles perforé",
        "cable_tray": "Chemin de câbles", "buried": "Enterré", "conduit": "Conduit", "air": "Pose à l'air",
        "true": "Oui", "false": "Non", "yes": "Oui", "no": "Non",
        "data_center": "Centre de données", "ups": "Onduleur / UPS", "linear": "Linéaire",
        "critical": "Critique", "continuous": "Continu", "n_plus_1": "N+1", "tn-s": "TN-S", "tns": "TN-S",
    },
    "en": {
        "AC": "AC", "DC": "DC", "three_phase": "Three-phase", "single_phase": "Single-phase",
        "kva": "Apparent power (kVA)", "kw": "Active power (kW)", "current": "Direct current (A)",
        "copper": "Copper", "cu": "Copper", "aluminum": "Aluminium", "alu": "Aluminium",
        "xlpe": "XLPE", "pvc": "PVC", "perforated_tray": "Perforated cable tray",
        "cable_tray": "Cable tray", "buried": "Buried", "conduit": "Conduit", "air": "Free air",
        "true": "Yes", "false": "No", "yes": "Yes", "no": "No",
        "data_center": "Data center", "ups": "UPS", "linear": "Linear",
        "critical": "Critical", "continuous": "Continuous", "n_plus_1": "N+1", "tn-s": "TN-S", "tns": "TN-S",
    },
}


def _label_value(value: Any, lang: str) -> str:
    if isinstance(value, bool):
        return _t(lang, "Oui", "Yes") if value else _t(lang, "Non", "No")
    text = _clean(value)
    low = text.lower()
    labels = VALUE_LABELS[lang]
    return labels.get(text, labels.get(low, text.replace("_", " ").strip()))


def _status_label(value: Any, lang: str) -> str:
    raw = _clean(value, "").upper().replace(" ", "_")
    ok = raw in {"PASS", "COMPLIANT", "CONFORME", "OK", "VERIFIED", "VALID"}
    bad = raw in {"FAIL", "FAILED", "NON_COMPLIANT", "NON_CONFORME", "KO"}
    if ok:
        return _t(lang, "Conforme", "Compliant")
    if bad:
        return _t(lang, "Non conforme", "Non-compliant")
    return _clean(value, _t(lang, "À vérifier", "To be checked"))


def _logo_tempfile(data_url: Any) -> str | None:
    if not data_url:
        return None
    try:
        text = str(data_url)
        suffix = ".png"
        if text.lower().startswith("data:") and "," in text:
            header, encoded = text.split(",", 1)
            low = header.lower()
            if "jpeg" in low or "jpg" in low:
                suffix = ".jpg"
            elif "webp" in low:
                suffix = ".webp"
            raw = base64.b64decode(encoded, validate=False)
        else:
            raw = base64.b64decode(text, validate=False)
        if len(raw) < 32 or len(raw) > 2_500_000:
            return None
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(raw)
        tmp.close()
        return tmp.name
    except (binascii.Error, ValueError, OSError):
        return None


def _payload_parts(payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    metadata = _as_dict(payload.get("metadata") or payload.get("report_metadata"))
    logos = _as_dict(payload.get("logos"))
    result = _as_dict(payload.get("results") or payload.get("result") or payload.get("data"))
    form_data = _as_dict(payload.get("formData") or payload.get("form_data") or payload.get("inputs") or result.get("input_payload") or result.get("request") or result.get("payload"))
    return metadata, logos, result, form_data


def _merged_inputs(result: dict[str, Any], form_data: dict[str, Any]) -> dict[str, Any]:
    """Merge explicit export formData with engine echoes without exposing internal result fields.
    Explicit formData wins; result input aliases only fill missing user input values.
    """
    merged: dict[str, Any] = {}
    for candidate in [
        result.get("input_payload"),
        result.get("request"),
        result.get("payload"),
        result.get("input"),
        result.get("inputs"),
        result.get("user_inputs"),
        form_data,
    ]:
        if isinstance(candidate, dict):
            for key, value in candidate.items():
                if value not in (None, "", [], {}):
                    merged[key] = value
    return merged


INPUT_ALIASES: dict[str, list[str]] = {
    "current_type": ["current_type", "network_current_type", "type_current"],
    "system_type": ["system_type", "network_type", "phase_system", "phases", "system"],
    "input_mode": ["input_mode", "calculation_mode", "mode", "load_input_mode"],
    "power_kva": ["power_kva", "apparent_power_kva", "s_kva", "load_kva", "kva", "power_s_kva"],
    "power_kw": ["power_kw", "active_power_kw", "p_kw", "load_kw", "kw", "power_p_kw"],
    "current_a": ["current_a", "ib_a", "load_current_a", "design_current_a", "current", "nominal_current_a"],
    "voltage": ["voltage", "voltage_v", "u_v", "line_voltage_v", "nominal_voltage_v", "rated_voltage_v", "u_line_v"],
    "length_m": ["length_m", "cable_length_m", "cable_length", "length", "route_length_m", "distance_m", "l_m"],
    "conductor_material": ["conductor_material", "material", "cable_material"],
    "insulation_type": ["insulation_type", "insulation", "cable_insulation"],
    "installation_method": ["installation_method", "installation", "laying_method", "pose_method", "mounting_method"],
    "ambient_temperature": ["ambient_temperature", "ambient_temperature_c", "temperature_c", "ambient_temp_c"],
    "grouping_circuits": ["grouping_circuits", "grouped_circuits", "number_of_circuits", "circuits_grouped", "circuit_count"],
    "future_margin_percent": ["future_margin_percent", "future_margin", "design_margin_percent", "margin_percent", "growth_margin_percent"],
    "max_voltage_drop_percent": ["max_voltage_drop_percent", "voltage_drop_limit_percent", "voltage_drop_limit", "max_du_percent", "du_limit_percent"],
    "power_factor": ["power_factor", "cos_phi", "cosphi", "pf"],
    "neutral_present": ["neutral_present", "has_neutral", "with_neutral", "neutral", "n_present"],
    "earthing_system": ["earthing_system", "grounding_system", "earthing", "sl_t", "slt"],
    "environment": ["environment", "site_environment", "application_environment"],
    "equipment_type": ["equipment_type", "load_type", "supplied_equipment", "equipment"],
    "load_behavior": ["load_behavior", "load_profile", "load_nature"],
}


def _input_value(form_data: dict[str, Any], key: str) -> Any:
    aliases = INPUT_ALIASES.get(key, [key])
    for alias in aliases:
        value = form_data.get(alias)
        if value not in (None, "", [], {}):
            return value
    return None


def _is_three_phase(value: Any) -> bool:
    text = str(value or "").lower()
    return any(token in text for token in ["three", "tri", "3p", "3 phase", "3-phase", "triphas"])


def _is_truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value or "").strip().lower()
    return text in {"1", "true", "yes", "oui", "y", "with", "present", "présent"}


def _row(label: str, value: Any, unit: str = "", lang: str = "fr") -> list[str] | None:
    if value in (None, "", [], {}):
        return None
    text = _label_value(value, lang)
    if unit and text != "-":
        text = f"{text} {unit}".strip()
    return [label, text]


def _user_input_rows(form_data: dict[str, Any], lang: str) -> list[list[str]]:
    labels = {
        "fr": {
            "current_type": "Type de courant", "system_type": "Système", "input_mode": "Mode de saisie",
            "power_kva": "Puissance apparente", "power_kw": "Puissance active", "current_a": "Courant saisi",
            "voltage": "Tension", "length_m": "Longueur du câble", "conductor_material": "Matériau conducteur",
            "insulation_type": "Isolation", "installation_method": "Mode de pose", "ambient_temperature": "Température ambiante",
            "grouping_circuits": "Circuits groupés", "future_margin_percent": "Marge d'évolution additionnelle",
            "max_voltage_drop_percent": "Chute de tension maximale", "power_factor": "Facteur de puissance",
            "neutral_present": "Neutre présent", "earthing_system": "Schéma de liaison à la terre",
            "environment": "Environnement", "equipment_type": "Équipement alimenté", "load_behavior": "Comportement de charge",
        },
        "en": {
            "current_type": "Current type", "system_type": "System", "input_mode": "Input mode",
            "power_kva": "Apparent power", "power_kw": "Active power", "current_a": "Entered current",
            "voltage": "Voltage", "length_m": "Cable length", "conductor_material": "Conductor material",
            "insulation_type": "Insulation", "installation_method": "Installation method", "ambient_temperature": "Ambient temperature",
            "grouping_circuits": "Grouped circuits", "future_margin_percent": "Additional future margin",
            "max_voltage_drop_percent": "Maximum voltage drop", "power_factor": "Power factor",
            "neutral_present": "Neutral present", "earthing_system": "Earthing system",
            "environment": "Environment", "equipment_type": "Supplied equipment", "load_behavior": "Load behaviour",
        },
    }[lang]
    units = {
        "power_kva": "kVA", "power_kw": "kW", "current_a": "A", "voltage": "V", "length_m": "m",
        "ambient_temperature": "°C", "future_margin_percent": "%", "max_voltage_drop_percent": "%",
    }
    ordered_keys = [
        "current_type", "system_type", "input_mode", "power_kva", "power_kw", "current_a", "voltage", "length_m",
        "conductor_material", "insulation_type", "installation_method", "ambient_temperature", "grouping_circuits",
        "future_margin_percent", "max_voltage_drop_percent", "power_factor", "neutral_present", "earthing_system",
        "environment", "equipment_type", "load_behavior",
    ]
    rows = [[_t(lang, "Champ", "Field"), _t(lang, "Valeur", "Value")]]
    for key in ordered_keys:
        row = _row(labels[key], _input_value(form_data, key), units.get(key, ""), lang)
        if row:
            rows.append(row)
    if len(rows) == 1:
        rows.append([_t(lang, "Information", "Information"), _t(lang, "Aucune donnée utilisateur structurée reçue dans le formulaire d'export.", "No structured user input received in the export form.")])
    return rows


def _extract_numbers(result: dict[str, Any]) -> dict[str, Any]:
    selected = _as_dict(result.get("selected_cable"))
    optimized = _as_dict(result.get("optimized_cable"))
    selected_nested = _as_dict(optimized.get("selected"))
    contract = _as_dict(result.get("h110zt_section_contract") or result.get("section_contract") or result.get("canonical_section_contract"))
    source = {"contract": contract, "selected": selected, "optimized": optimized, "selected_nested": selected_nested, "root": result}
    section = _first_path(source, ["contract.section_mm2", "contract.section_per_cable_mm2", "selected.section_mm2", "optimized.section_mm2", "selected_nested.section_mm2"])
    parallel = _first_path(source, ["contract.parallel_cables", "contract.parallel_count", "selected.parallel_cables", "selected.parallel_count", "optimized.parallel_cables"]) or 1
    ib = _first_path(source, ["contract.ib_a", "contract.design_current_a", "selected.ib_a", "selected.design_current_a", "optimized.ib_a", "root.design_current_a", "root.required_current_with_margin_a"])
    iz = _first_path(source, ["contract.iz_total_a", "contract.corrected_ampacity_total_a", "selected.iz_total_a", "selected.corrected_ampacity_total_a", "selected.ampacity_a", "optimized.iz_total_a", "selected_nested.corrected_ampacity_total_a"])
    vdrop = _first_path(source, ["contract.voltage_drop_percent", "selected.voltage_drop_percent", "optimized.voltage_drop_percent", "selected_nested.voltage_drop_percent"])
    margin = _first_path(source, ["contract.thermal_margin_percent", "contract.margin_percent", "selected.thermal_margin_percent", "selected.ampacity_margin_percent", "optimized.thermal_margin_percent"])
    n_ib = _num(ib)
    n_iz = _num(iz)
    if margin is None and n_ib and n_iz is not None:
        margin = ((n_iz - n_ib) / n_ib) * 100
    return {
        "selected": selected, "optimized": optimized, "contract": contract,
        "section": section, "parallel": parallel, "ib": ib, "iz": iz, "vdrop": vdrop, "margin": margin,
        "status": _first_path(source, ["contract.status", "contract.cable_status", "selected.status", "optimized.status", "root.cable_status", "root.status"]),
        "composition": _first_path(source, ["contract.composition_display", "contract.composition", "selected.composition_display", "selected.cable_composition_display", "optimized.composition_display", "optimized.composition"]),
        "limiting": _first_path(source, ["contract.limiting_constraint", "selected.limiting_constraint", "optimized.limiting_constraint"]),
    }


def _correction_text(result: dict[str, Any], numbers: dict[str, Any], lang: str) -> str:
    cf = _as_dict(result.get("correction_factors") or numbers["selected"].get("correction_factors") or numbers["contract"].get("correction_factors"))
    parts: list[str] = []
    mapping = [
        ("K1", _t(lang, "pose", "installation")), ("K2", _t(lang, "groupement", "grouping")),
        ("K3", _t(lang, "température", "temperature")), ("Kn", _t(lang, "neutre/harmoniques", "neutral/harmonics")),
        ("Ks", _t(lang, "service", "service")),
    ]
    for key, label in mapping:
        val = _first(cf.get(key), result.get(key))
        if val not in (None, ""):
            parts.append(f"{key} ({label}) = {_fmt(val)}")
    total = _first(cf.get("K_final"), cf.get("global_correction_factor"), result.get("global_correction_factor"))
    if total not in (None, ""):
        parts.append(f"K total = {_fmt(total)}")
    return "; ".join(parts) if parts else _t(lang, "Facteurs détaillés non exposés; K intégré dans l'Iz corrigé.", "Detailed factors not exposed; K included in corrected Iz.")


def _calculation_rows(form_data: dict[str, Any], result: dict[str, Any], numbers: dict[str, Any], lang: str) -> list[list[str]]:
    rows = [[_t(lang, "Étape", "Step"), _t(lang, "Formule / contrôle", "Formula / check"), _t(lang, "Résultat", "Result")]]
    raw_mode = _input_value(form_data, "input_mode")
    mode = str(raw_mode or "").lower()
    voltage = _num(_input_value(form_data, "voltage"))
    kva = _num(_input_value(form_data, "power_kva"))
    kw = _num(_input_value(form_data, "power_kw"))
    current = _num(_input_value(form_data, "current_a"))
    pf = _num(_input_value(form_data, "power_factor"))
    system_raw = _input_value(form_data, "system_type")
    if ("kva" in mode or "apparent" in mode) and kva and voltage and _is_three_phase(system_raw):
        formula = f"Ib = (S × 1000) / (√3 × U) = ({_fmt(kva, 'kVA')} × 1000) / (√3 × {_fmt(voltage, 'V')})"
    elif ("kw" in mode or "active" in mode or "active" in mode) and kw and voltage and pf and _is_three_phase(system_raw):
        formula = f"Ib = (P × 1000) / (√3 × U × cosφ) = ({_fmt(kw, 'kW')} × 1000) / (√3 × {_fmt(voltage, 'V')} × {_fmt(pf)})"
    elif ("current" in mode or "courant" in mode) and current:
        formula = _t(lang, f"Ib = courant saisi = {_fmt(current, 'A')}", f"Ib = entered current = {_fmt(current, 'A')}")
    else:
        formula = _t(lang, "Formule sélectionnée selon le mode de saisie et le type de réseau.", "Formula selected according to input mode and network type.")
    rows.append([_t(lang, "Détermination du courant de base", "Base current determination"), formula, _fmt(numbers["ib"], "A")])
    rows.append([_t(lang, "Courant de calcul retenu", "Design current used"), _t(lang, "Ib = courant de base majoré par la marge d'évolution additionnelle si applicable.", "Ib = base current increased by the additional future margin where applicable."), _fmt(numbers["ib"], "A")])
    rows.append([_t(lang, "Facteurs de correction K", "K correction factors"), _t(lang, "K = produit des coefficients applicables.", "K = product of applicable derating factors."), _correction_text(result, numbers, lang)])
    rows.append([_t(lang, "Intensité admissible corrigée", "Corrected current-carrying capacity"), f"Iz corrigé = Iz table × K total × {_t(lang, 'nombre de parallèles', 'parallel runs')} = {_fmt(numbers['iz'], 'A')}", _fmt(numbers["iz"], "A")])
    rows.append([_t(lang, "Marge thermique", "Thermal margin"), f"Marge = (Iz - Ib) / Ib × 100 = ({_fmt(numbers['iz'], 'A')} - {_fmt(numbers['ib'], 'A')}) / {_fmt(numbers['ib'], 'A')} × 100", _fmt(numbers["margin"], "%")])
    rows.append([_t(lang, "Chute de tension", "Voltage drop"), _t(lang, f"∆U% déterminée avec L = {_fmt(_input_value(form_data, 'length_m'), 'm')}, Ib = {_fmt(numbers['ib'], 'A')}, S = {_fmt(numbers['section'], 'mm²')}", f"∆U% determined with L = {_fmt(_input_value(form_data, 'length_m'), 'm')}, Ib = {_fmt(numbers['ib'], 'A')}, S = {_fmt(numbers['section'], 'mm²')}") , _fmt(numbers["vdrop"], "%")])
    rows.append([_t(lang, "Règle de sélection", "Selection rule"), _t(lang, "Iz ≥ Ib et ∆U ≤ limite utilisateur; section minimale conforme privilégiée.", "Iz ≥ Ib and ∆U ≤ user limit; minimum compliant section is preferred."), _t(lang, "Conforme", "Compliant") if _status_label(numbers.get("status"), lang) in [_t(lang, "Conforme", "Compliant")] else _status_label(numbers.get("status"), lang)])
    return rows


def _options_rows(result: dict[str, Any], numbers: dict[str, Any], lang: str) -> list[list[str]]:
    options = _as_list(result.get("h110zzg_options_analytics") or result.get("evaluated_options"))
    comparative = _as_dict(result.get("comparative_analysis"))
    if not options:
        options = _as_list(comparative.get("top_options") or comparative.get("options"))
    selected_section = _num(numbers["section"])
    clean_options = []
    for item in options:
        if not isinstance(item, dict):
            continue
        section = _num(_first(item.get("section_mm2"), item.get("section"), item.get("section_per_cable_mm2")))
        iz = _num(_first(item.get("iz_total_a"), item.get("iz_a"), item.get("corrected_ampacity_total_a"), item.get("corrected_ampacity_a"), item.get("ampacity_a")))
        vdrop = _first(item.get("voltage_drop_percent"), item.get("du_percent"), item.get("voltage_drop_pct"))
        margin = _first(item.get("thermal_margin_percent"), item.get("ampacity_margin_percent"), item.get("margin_percent"))
        if margin is None and iz is not None and _num(numbers["ib"]):
            margin = ((iz - _num(numbers["ib"])) / _num(numbers["ib"])) * 100
        selected = item.get("selected") is True or (selected_section is not None and section == selected_section)
        if section is None:
            continue
        clean_options.append({"section": section, "iz": iz, "vdrop": vdrop, "margin": margin, "selected": selected})
    clean_options.sort(key=lambda x: x["section"])
    if selected_section is not None:
        below = [x for x in clean_options if x["section"] < selected_section][-4:]
        selected_rows = [x for x in clean_options if x["section"] == selected_section][:1]
        above = [x for x in clean_options if x["section"] > selected_section][:3]
        clean_options = below + selected_rows + above
    else:
        clean_options = clean_options[:8]
    rows = [[_t(lang, "Section candidate", "Candidate section"), "Iz", "∆U", _t(lang, "Marge", "Margin"), _t(lang, "Critère", "Criterion"), _t(lang, "Sélection", "Selected")]]
    for item in clean_options:
        m = _num(item["margin"])
        if item["selected"]:
            crit = _t(lang, "Section minimale conforme retenue", "Selected minimum compliant section")
            sel = _t(lang, "Oui", "Yes")
        elif m is not None and m < 0:
            crit = _t(lang, "Thermique insuffisante", "Insufficient ampacity")
            sel = "-"
        else:
            crit = _t(lang, "Candidat conforme", "Compliant candidate")
            sel = "-"
        rows.append([_fmt(item["section"], "mm²"), _fmt(item["iz"], "A"), _fmt(item["vdrop"], "%"), _fmt(item["margin"], "%"), crit, sel])
    if len(rows) == 1:
        rows.append(["-", "-", "-", "-", _t(lang, "Options non exposées dans le résultat reçu", "Options not exposed in the received result"), "-"])
    return rows


def _parallel_count_from_item(item: dict[str, Any]) -> int:
    for key in ["parallel_cables", "parallel_count", "parallel_per_phase", "count"]:
        n = _num(item.get(key))
        if n:
            return int(n)
    label = str(_first(item.get("display_label"), item.get("composition_display"), item.get("composition"), ""))
    m = re.search(r"(\d+)\s*(?:c[aâ]bles|cables|x)", label, re.I)
    if m:
        return int(m.group(1))
    return 99


def _alternatives_rows(result: dict[str, Any], numbers: dict[str, Any], lang: str) -> list[list[str]]:
    alternatives = _as_list(result.get("be_multicable_solutions") or result.get("engineering_parallel_alternatives") or result.get("parallel_alternatives"))
    selected_section = _num(numbers["section"])
    ib = _num(numbers["ib"])
    clean = []
    for item in alternatives:
        if not isinstance(item, dict):
            continue
        per = _num(_first(item.get("section_per_cable_mm2"), item.get("section_mm2")))
        par = _parallel_count_from_item(item)
        if selected_section is not None and per is not None and par > 1 and per >= selected_section:
            continue
        iz = _num(_first(item.get("iz_total_a"), item.get("iz_a"), item.get("corrected_ampacity_total_a"), item.get("corrected_ampacity_a")))
        if iz is not None and ib is not None and iz < ib:
            continue
        margin = _first(item.get("thermal_margin_percent"), item.get("margin_percent"))
        if margin is None and iz is not None and ib:
            margin = ((iz - ib) / ib) * 100
        label = _clean(_first(item.get("display_label"), item.get("composition_display"), item.get("composition")))
        if label == "-" and par != 99 and per:
            label = _t(lang, f"{par} câbles en parallèle par phase · {int(per)} mm² par câble", f"{par} parallel cables per phase · {int(per)} mm² per cable")
        eq = _first(item.get("equivalent_section_per_conductor_mm2"), item.get("total_equivalent_section_mm2"))
        clean.append({"par": par, "per": per, "eq": eq, "iz": iz, "vdrop": _first(item.get("voltage_drop_percent"), item.get("du_percent")), "margin": margin, "label": label})
    clean.sort(key=lambda x: (x["par"], x["per"] if x["per"] is not None else 9999))
    rows = [[_t(lang, "Configuration", "Configuration"), _t(lang, "Section/câble", "Section/cable"), _t(lang, "Équivalent", "Equivalent"), "Iz", _t(lang, "Marge", "Margin"), "∆U", _t(lang, "Statut", "Status")]]
    for item in clean[:8]:
        m = _num(item["margin"])
        status = _t(lang, "Validation BE requise", "Engineering validation required")
        if m is not None and m < 10:
            status = _t(lang, "Validation renforcée", "Enhanced validation")
        rows.append([item["label"], _fmt(item["per"], "mm²"), _fmt(item["eq"], "mm²"), _fmt(item["iz"], "A"), _fmt(item["margin"], "%"), _fmt(item["vdrop"], "%"), status])
    if len(rows) == 1:
        rows.append([_t(lang, "Aucune alternative exploitable exposée", "No usable alternative exposed"), "-", "-", "-", "-", "-", "-"])
    return rows


def _recommendation_rows(form_data: dict[str, Any], numbers: dict[str, Any], lang: str) -> list[list[str]]:
    rows = [[_t(lang, "Priorité", "Priority"), _t(lang, "Recommandation", "Recommendation"), _t(lang, "Justification / contrôle attendu", "Rationale / expected check")]]
    high = _t(lang, "Haute", "High")
    med = _t(lang, "Moyenne", "Medium")
    normal = _t(lang, "Normale", "Normal")
    future_margin = _num(_input_value(form_data, "future_margin_percent"))
    if future_margin is None or abs(future_margin) < 1e-9:
        rows.append([
            high,
            _t(lang, "Confirmer que la charge renseignée correspond à la charge maximale de dimensionnement.", "Confirm that the entered load is the maximum design load."),
            _t(lang, "La marge d'évolution additionnelle est nulle. Vérifier que la puissance ou le courant saisi représente la charge maximale prévue, la puissance nominale/maximale de l'équipement ou le courant maximal constructeur. Si la valeur correspond seulement à la charge actuelle, prévoir une marge d'évolution adaptée afin d'éviter un sous-dimensionnement futur du câble.", "The additional future margin is zero. Check that the entered power or current represents the expected maximum load, equipment rated/maximum power, or manufacturer maximum current. If it only represents the current load, apply an appropriate future margin to avoid future cable undersizing."),
        ])
    if _is_truthy(_input_value(form_data, "neutral_present")):
        composition_text = str(numbers.get("composition") or "").upper()
        if "N" not in composition_text and "NEUT" not in composition_text:
            rows.append([
                high,
                _t(lang, "Clarifier le traitement du conducteur neutre.", "Clarify neutral conductor treatment."),
                _t(lang, "Le formulaire indique un neutre présent alors que la solution affichée ne montre pas explicitement le conducteur N. Confirmer si le neutre doit être dimensionné séparément, surtout en présence de charges non linéaires ou d'harmoniques.", "The form indicates a neutral conductor while the displayed solution does not explicitly show conductor N. Confirm whether the neutral must be sized separately, especially with non-linear loads or harmonics."),
            ])
    rows.extend([
        [high, _t(lang, "Valider les conditions réelles de pose avant exécution.", "Validate actual installation conditions before execution."), _t(lang, f"Contrôler cheminement, ventilation, proximité d'autres circuits, température, groupement et méthode de pose déclarée ({_label_value(_input_value(form_data, 'installation_method'), lang)}).", f"Check routing, ventilation, proximity to other circuits, temperature, grouping and declared installation method ({_label_value(_input_value(form_data, 'installation_method'), lang)}).")],
        [high, _t(lang, "Joindre les fiches fabricant du câble retenu et des accessoires.", "Attach manufacturer datasheets for the selected cable and accessories."), _t(lang, "Confirmer intensité admissible, rayon de courbure, cosses, borniers, presse-étoupes, serrage et compatibilité matériau/isolation.", "Confirm ampacity, bending radius, lugs, terminals, glands, tightening torque and material/insulation compatibility.")],
        [high, _t(lang, "Compléter la coordination de protection.", "Complete protection coordination."), _t(lang, "Vérifier surcharge, court-circuit minimal/maximal, pouvoir de coupure, sélectivité, protection des personnes et tenue thermique du câble.", "Verify overload, minimum/maximum short-circuit, breaking capacity, selectivity, protection of persons and cable thermal withstand.")],
        [med, _t(lang, "Conserver les hypothèses de calcul dans le dossier d'étude.", "Keep calculation assumptions in the design file."), f"Ib = {_fmt(numbers['ib'], 'A')}, Iz = {_fmt(numbers['iz'], 'A')}, {_t(lang, 'marge', 'margin')} = {_fmt(numbers['margin'], '%')}, ∆U = {_fmt(numbers['vdrop'], '%')}"],
        [normal, _t(lang, "Contrôler le respect chantier après pose.", "Check site compliance after installation."), _t(lang, "Une dégradation de pose, ventilation ou groupement peut réduire l'Iz réel et annuler la marge thermique.", "Degraded routing, ventilation or grouping can reduce actual Iz and cancel the thermal margin.")],
        [med, _t(lang, "Si une alternative multi-câbles est retenue, faire une note spécifique.", "If a multi-cable alternative is selected, prepare a dedicated note."), _t(lang, "Imposer longueurs identiques, même cheminement, équilibrage des courants, repérage, terminaux adaptés et contrôle thermographique après mise en service.", "Require identical lengths, same routing, current balancing, labelling, suitable terminals and thermographic inspection after commissioning.")],
    ])
    return rows


def _table(data: list[list[Any]], col_widths: list[float] | None = None, header: bool = True):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, Table, TableStyle

    body = ParagraphStyle("h110zzi_v1j_body", fontName="Helvetica", fontSize=7.4, leading=8.8, textColor=colors.HexColor("#334155"))
    head = ParagraphStyle("h110zzi_v1j_head", parent=body, fontName="Helvetica-Bold", textColor=colors.white)
    rendered = []
    for r, row in enumerate(data):
        rendered.append([Paragraph(_clean(cell), head if header and r == 0 else body) for cell in row])
    tbl = Table(rendered, colWidths=col_widths, hAlign="LEFT", repeatRows=1 if header else 0)
    style = [
        ("FONTSIZE", (0, 0), (-1, -1), 7.4),
        ("LEADING", (0, 0), (-1, -1), 8.8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")))
        style.append(("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"))
    tbl.setStyle(TableStyle(style))
    return tbl


def _build_cable_sizing_pdf_bytes(payload: dict[str, Any]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    metadata, logos, result, raw_form_data = _payload_parts(payload)
    form_data = _merged_inputs(result, raw_form_data)
    lang = _language(payload, metadata)
    numbers = _extract_numbers(result)

    title = _clean(metadata.get("report_title"), _t(lang, "Rapport détaillé de dimensionnement câble", "Detailed cable sizing report"))
    project = _clean(metadata.get("project_name"), _t(lang, "Projet non renseigné", "Unspecified project"))
    site = _clean(metadata.get("site_name"), _t(lang, "Site non renseigné", "Unspecified site"))
    reference = _clean(metadata.get("reference"), _t(lang, "Référence non renseignée", "Unspecified reference"))
    study_company = _clean(metadata.get("study_company"), _t(lang, "Entreprise d'étude non renseignée", "Study company not specified"))
    client_company = _clean(metadata.get("client_company"), _t(lang, "Client non renseigné", "Client not specified"))
    prepared_by = _clean(metadata.get("prepared_by"), _t(lang, "Ingénieur non renseigné", "Engineer not specified"))
    report_date = _clean(metadata.get("report_date"), datetime.now().strftime("%Y-%m-%d"))

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=12*mm, leftMargin=12*mm, topMargin=11*mm, bottomMargin=11*mm)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h110zzi_v1j_h1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=11.2, leading=13.2, textColor=colors.HexColor("#0F172A"), spaceBefore=5, spaceAfter=4)
    h2 = ParagraphStyle("h110zzi_v1j_h2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=9, leading=10.5, textColor=colors.HexColor("#1E3A8A"), spaceBefore=4, spaceAfter=3)
    body = ParagraphStyle("h110zzi_v1j_text", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.9, leading=9.7, textColor=colors.HexColor("#334155"), spaceAfter=2)
    title_style = ParagraphStyle("h110zzi_v1j_title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=15.5, leading=18, textColor=colors.HexColor("#0F172A"), spaceAfter=5)

    story: list[Any] = []
    logo_study = _logo_tempfile(logos.get("study_company_logo_data_url") or metadata.get("study_company_logo_data_url"))
    logo_client = _logo_tempfile(logos.get("client_logo_data_url") or metadata.get("client_logo_data_url"))
    cells = []
    for logo_path, fallback in [(logo_study, study_company), (logo_client, client_company)]:
        if logo_path:
            try:
                cells.append(Image(logo_path, width=33*mm, height=15*mm, kind="proportional"))
            except Exception:
                cells.append(Paragraph(f"<b>{fallback}</b>", body))
        else:
            cells.append(Paragraph(f"<b>{fallback}</b>", body))
    header = Table([[cells[0], Paragraph(f"<b>{title}</b><br/>{project}<br/>{reference}", body), cells[1]]], colWidths=[39*mm, 96*mm, 39*mm])
    header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(header)
    story.append(Spacer(1, 5))
    story.append(Paragraph(title, title_style))
    story.append(Paragraph(_t(lang, "Dossier de calcul structuré pour revue technique et validation bureau d'études.", "Structured calculation file for technical review and engineering validation."), body))

    metadata_rows = [
        [_t(lang, "Champ", "Field"), _t(lang, "Valeur", "Value"), _t(lang, "Champ", "Field"), _t(lang, "Valeur", "Value")],
        [_t(lang, "Projet", "Project"), project, _t(lang, "Site", "Site"), site],
        [_t(lang, "Référence", "Reference"), reference, _t(lang, "Date", "Date"), report_date],
        [_t(lang, "Entreprise d'étude", "Study company"), study_company, _t(lang, "Entreprise cliente", "Client company"), client_company],
        [_t(lang, "Préparé par", "Prepared by"), prepared_by, _t(lang, "Langue du rapport", "Report language"), _t(lang, "Français", "English")],
    ]
    story.append(_table(metadata_rows, [30*mm, 56*mm, 32*mm, 56*mm]))

    story.append(Paragraph(_t(lang, "1. Données d'entrée utilisateur", "1. User input data"), h1))
    story.append(Paragraph(_t(lang, "Bloc unique des informations explicitement nécessaires au dimensionnement. Les résultats, états internes et sources techniques de l'outil ne sont pas mélangés avec les données d'entrée.", "Single block of information explicitly required for sizing. Results, internal states and tool source fields are not mixed with user input data."), body))
    story.append(_table(_user_input_rows(form_data, lang), [58*mm, 116*mm]))

    story.append(Paragraph(_t(lang, "2. Preuves de calcul et chaîne de détermination", "2. Calculation evidence and determination chain"), h1))
    story.append(Paragraph(_t(lang, "Cette section présente les équations, substitutions numériques et contrôles qui justifient le passage des données d'entrée vers la section retenue.", "This section presents equations, numerical substitutions and checks supporting the transition from input data to the selected section."), body))
    story.append(_table(_calculation_rows(form_data, result, numbers, lang), [40*mm, 91*mm, 43*mm]))

    story.append(Paragraph(_t(lang, "3. Résultat retenu et justification du choix", "3. Selected result and choice justification"), h1))
    result_rows = [[_t(lang, "Champ", "Field"), _t(lang, "Valeur", "Value")]]
    result_items = [
        (_t(lang, "Solution retenue", "Selected solution"), _first(numbers["composition"], f"{_fmt(numbers['section'], 'mm²')}")),
        (_t(lang, "Section par câble", "Section per cable"), _fmt(numbers["section"], "mm²")),
        (_t(lang, "Nombre de câbles en parallèle", "Parallel cable count"), _fmt(numbers["parallel"], "", 0)),
        (_t(lang, "Ib retenu", "Selected Ib"), _fmt(numbers["ib"], "A")),
        (_t(lang, "Iz corrigé total", "Total corrected Iz"), _fmt(numbers["iz"], "A")),
        (_t(lang, "Marge thermique", "Thermal margin"), _fmt(numbers["margin"], "%")),
        (_t(lang, "Chute de tension", "Voltage drop"), _fmt(numbers["vdrop"], "%")),
        (_t(lang, "Statut", "Status"), _status_label(numbers["status"], lang)),
    ]
    if _clean(numbers.get("limiting")) != "-":
        result_items.append((_t(lang, "Contrainte dimensionnante", "Sizing constraint"), _clean(numbers["limiting"])))
    result_items.append((_t(lang, "Motif de sélection", "Selection rationale"), _t(lang, "La section retenue est le premier candidat vérifiant simultanément Iz ≥ Ib et ∆U ≤ limite avec les hypothèses déclarées.", "The selected section is the first candidate simultaneously satisfying Iz ≥ Ib and ∆U ≤ limit with the declared assumptions.")))
    result_rows += [[a, b] for a, b in result_items if b not in (None, "", "-")]
    story.append(_table(result_rows, [58*mm, 116*mm]))

    story.append(Paragraph(_t(lang, "Matrice compacte de choix des sections candidates", "Compact candidate-section decision matrix"), h2))
    story.append(Paragraph(_t(lang, "Les sections très éloignées du seuil sont masquées pour conserver un rapport compact. Elles restent non retenues dans le calcul.", "Sections far from the decision threshold are hidden to keep the report compact. They remain unselected in the calculation."), body))
    story.append(_table(_options_rows(result, numbers, lang), [25*mm, 24*mm, 19*mm, 23*mm, 60*mm, 23*mm]))

    story.append(Paragraph(_t(lang, "Alternatives multi-câbles réellement exploitables", "Usable multi-cable alternatives"), h2))
    story.append(_table(_alternatives_rows(result, numbers, lang), [45*mm, 23*mm, 24*mm, 20*mm, 22*mm, 18*mm, 28*mm]))

    story.append(Paragraph(_t(lang, "4. Recommandations techniques pour validation BE", "4. Engineering validation recommendations"), h1))
    story.append(_table(_recommendation_rows(form_data, numbers, lang), [20*mm, 58*mm, 96*mm]))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 6.7)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(12*mm, 7*mm, f"{project} - {_t(lang, 'Rapport de dimensionnement câble', 'Cable sizing report')}")
        canvas.drawRightString(198*mm, 7*mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    pdf = buffer.getvalue()
    buffer.close()
    for path in [logo_study, logo_client]:
        if path:
            try:
                Path(path).unlink(missing_ok=True)
            except Exception:
                pass
    return pdf


@router.post("/cable-sizing/pdf")
def export_detailed_cable_sizing_pdf(payload: dict[str, Any]) -> Response:
    try:
        metadata, _logos, _result, _form_data = _payload_parts(payload)
        pdf_bytes = _build_cable_sizing_pdf_bytes(payload)
        filename = _safe_filename(metadata.get("file_name") or metadata.get("project_name") or "rapport_dimensionnement_cable")
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF report generation failed: {exc}") from exc

# H1.10ZZI_V1N_PDF_REPORT_NORMATIVE_REFERENCES_SECTION START
# This override keeps the V1M/V1K PDF report behaviour and adds a client-facing
# normative/technical references section without claiming a certification that the
# calculation engine has not proved. It removes earlier duplicated PDF routes for
# the same path at import time, then registers the upgraded endpoint.
import base64 as _h110zzi_v1n_base64
import binascii as _h110zzi_v1n_binascii
import io as _h110zzi_v1n_io
import re as _h110zzi_v1n_re
import tempfile as _h110zzi_v1n_tempfile
from datetime import datetime as _h110zzi_v1n_datetime
from pathlib import Path as _h110zzi_v1n_Path
from typing import Any as _h110zzi_v1n_Any

from fastapi import HTTPException as _H110ZZI_V1N_HTTPException
from fastapi.responses import Response as _H110ZZI_V1N_Response


def _h110zzi_v1n_dict(value: _h110zzi_v1n_Any) -> dict:
    return value if isinstance(value, dict) else {}


def _h110zzi_v1n_list(value: _h110zzi_v1n_Any) -> list:
    return value if isinstance(value, list) else []


def _h110zzi_v1n_clean(value: _h110zzi_v1n_Any, default: str = "-") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def _h110zzi_v1n_num(value: _h110zzi_v1n_Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _h110zzi_v1n_fmt(value: _h110zzi_v1n_Any, unit: str = "", decimals: int = 2) -> str:
    n = _h110zzi_v1n_num(value)
    if n is None:
        return "-"
    if abs(n - round(n)) < 1e-9:
        s = str(int(round(n)))
    else:
        s = (f"{n:.{decimals}f}").rstrip("0").rstrip(".")
    return f"{s} {unit}".strip()


def _h110zzi_v1n_get(source: dict, *keys: str) -> _h110zzi_v1n_Any:
    for key in keys:
        cur: _h110zzi_v1n_Any = source
        ok = True
        for part in key.split("."):
            if isinstance(cur, dict) and part in cur and cur[part] not in (None, ""):
                cur = cur[part]
            else:
                ok = False
                break
        if ok:
            return cur
    return None


def _h110zzi_v1n_safe_filename(value: str) -> str:
    value = _h110zzi_v1n_clean(value, "rapport_dimensionnement_cable")
    value = _h110zzi_v1n_re.sub(r"[^A-Za-z0-9_.-]+", "_", value)
    return (value.strip("._-") or "rapport_dimensionnement_cable")[:90]


def _h110zzi_v1n_bool_yes(value: _h110zzi_v1n_Any, lang: str) -> str:
    yes = "Oui" if lang == "fr" else "Yes"
    no = "Non" if lang == "fr" else "No"
    if isinstance(value, bool):
        return yes if value else no
    text = str(value).strip().lower()
    if text in {"true", "yes", "oui", "1", "y"}:
        return yes
    if text in {"false", "no", "non", "0", "n"}:
        return no
    return _h110zzi_v1n_clean(value)


def _h110zzi_v1n_map(value: _h110zzi_v1n_Any, mapping: dict, default: str | None = None) -> str:
    raw = _h110zzi_v1n_clean(value, "")
    if not raw:
        return default or "-"
    return mapping.get(raw.lower(), mapping.get(raw, raw.replace("_", " ")))


def _h110zzi_v1n_logo_path(data_url: str | None) -> str | None:
    if not data_url:
        return None
    try:
        text = str(data_url)
        suffix = ".png"
        if text.lower().startswith("data:") and "," in text:
            header, encoded = text.split(",", 1)
            if "jpeg" in header.lower() or "jpg" in header.lower():
                suffix = ".jpg"
            elif "webp" in header.lower():
                suffix = ".webp"
            raw = _h110zzi_v1n_base64.b64decode(encoded, validate=False)
        else:
            raw = _h110zzi_v1n_base64.b64decode(text, validate=False)
        if len(raw) < 32 or len(raw) > 2_500_000:
            return None
        tmp = _h110zzi_v1n_tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(raw)
        tmp.close()
        return tmp.name
    except (_h110zzi_v1n_binascii.Error, ValueError, OSError):
        return None


def _h110zzi_v1n_translate(lang: str) -> dict[str, str]:
    if lang == "en":
        return {
            "title": "Detailed cable sizing report",
            "subtitle": "Structured calculation file for engineering review and validation.",
            "field": "Field",
            "value": "Value",
            "project": "Project",
            "site": "Site",
            "reference": "Reference",
            "date": "Date",
            "study_company": "Study company",
            "client_company": "Client company",
            "prepared_by": "Prepared by",
            "language": "Report language",
            "lang_value": "English",
            "inputs_title": "1. User input data",
            "inputs_note": "Single block of information required for sizing. Results, internal states and technical sources are not mixed with input data.",
            "calc_title": "2. Calculation evidence and determination chain",
            "calc_note": "This section shows equations, numerical substitutions and checks supporting the selected cable section.",
            "step": "Step",
            "formula": "Formula / check",
            "result": "Result",
            "base_current": "Base current determination",
            "design_current": "Design current retained",
            "k_factors": "Correction factors K",
            "corrected_ampacity": "Corrected admissible current",
            "thermal_margin": "Thermal margin",
            "voltage_drop": "Voltage drop",
            "selection_rule": "Selection rule",
            "result_title": "3. Selected result and justification",
            "solution": "Selected solution",
            "section": "Section per cable",
            "parallel": "Parallel cables",
            "ib": "Ib retained",
            "iz": "Corrected Iz total",
            "status": "Status",
            "selection_reason": "Selection reason",
            "matrix_title": "Compact candidate-section selection matrix",
            "matrix_note": "Sections far from the threshold are hidden to keep the report compact. They remain non-selected in the calculation.",
            "candidate": "Candidate section",
            "criterion": "Criterion",
            "selected": "Selected",
            "alt_title": "Usable multi-cable alternatives",
            "config": "Configuration",
            "total_phase": "Total section/phase",
            "refs_title": "4. Technical references and calculation scope",
            "refs_note": "This section identifies the technical references and engineering assumptions used for cable sizing. It is not a declaration of full regulatory compliance without manufacturer files and project validation.",
            "ref_family": "Reference / family",
            "taken_into_account": "Taken into account in the report",
            "limit_scope": "Scope / limit to validate",
            "reco_title": "5. Technical recommendations for engineering validation",
            "priority": "Priority",
            "recommendation": "Recommendation",
            "justification": "Justification / expected check",
            "high": "High",
            "medium": "Medium",
            "normal": "Normal",
            "compliant": "Compliant",
            "non_compliant": "Non-compliant",
            "yes": "Yes",
            "no": "No",
            "limit_confirm": "limit to be confirmed",
            "minimal_ok": "Minimum compliant section selected",
            "thermal_low": "Insufficient thermal capacity",
            "candidate_ok": "Compliant candidate",
            "alt_validation": "Engineering validation required",
            "alt_strong": "Reinforced validation",
            "be_note": "Engineering note: this report supports conductor sizing. It must be reviewed together with execution drawings, manufacturer data, actual installation conditions and site constraints before final approval.",
        }
    return {
        "title": "Rapport détaillé de dimensionnement câble",
        "subtitle": "Dossier de calcul structuré pour revue technique et validation bureau d'études.",
        "field": "Champ",
        "value": "Valeur",
        "project": "Projet",
        "site": "Site",
        "reference": "Référence",
        "date": "Date",
        "study_company": "Entreprise d'étude",
        "client_company": "Entreprise cliente",
        "prepared_by": "Préparé par",
        "language": "Langue du rapport",
        "lang_value": "Français",
        "inputs_title": "1. Données d'entrée utilisateur",
        "inputs_note": "Bloc unique des informations explicitement nécessaires au dimensionnement. Les résultats, états internes et sources techniques de l'outil ne sont pas mélangés avec les données d'entrée.",
        "calc_title": "2. Preuves de calcul et chaîne de détermination",
        "calc_note": "Cette section présente les équations, substitutions numériques et contrôles qui justifient le passage des données d'entrée vers la section retenue.",
        "step": "Étape",
        "formula": "Formule / contrôle",
        "result": "Résultat",
        "base_current": "Détermination du courant de base",
        "design_current": "Courant de calcul retenu",
        "k_factors": "Facteurs de correction K",
        "corrected_ampacity": "Intensité admissible corrigée",
        "thermal_margin": "Marge thermique",
        "voltage_drop": "Chute de tension",
        "selection_rule": "Règle de sélection",
        "result_title": "3. Résultat retenu et justification du choix",
        "solution": "Solution retenue",
        "section": "Section par câble",
        "parallel": "Nombre de câbles en parallèle",
        "ib": "Ib retenu",
        "iz": "Iz corrigé total",
        "status": "Statut",
        "selection_reason": "Motif de sélection",
        "matrix_title": "Matrice compacte de choix des sections candidates",
        "matrix_note": "Les sections très éloignées du seuil sont masquées pour conserver un rapport compact. Elles restent non retenues dans le calcul.",
        "candidate": "Section candidate",
        "criterion": "Critère",
        "selected": "Sélection",
        "alt_title": "Alternatives multi-câbles réellement exploitables",
        "config": "Configuration",
        "total_phase": "Section totale/phase",
        "refs_title": "4. R\u00e9f\u00e9rences techniques et p\u00e9rim\u00e8tre du calcul",
        "refs_note": "Cette section pr\u00e9sente les r\u00e9f\u00e9rences techniques et les hypoth\u00e8ses d\u2019ing\u00e9nierie utilis\u00e9es pour le dimensionnement du c\u00e2ble. Elle ne constitue pas une d\u00e9claration de conformit\u00e9 r\u00e9glementaire compl\u00e8te sans fiches fabricant et validation du projet.",
        "ref_family": "Référence / famille",
        "taken_into_account": "Pris en compte dans le rapport",
        "limit_scope": "Périmètre / limite à valider",
        "reco_title": "5. Recommandations techniques pour validation BE",
        "priority": "Priorité",
        "recommendation": "Recommandation",
        "justification": "Justification / contrôle attendu",
        "high": "Haute",
        "medium": "Moyenne",
        "normal": "Normale",
        "compliant": "Conforme",
        "non_compliant": "Non conforme",
        "yes": "Oui",
        "no": "Non",
        "limit_confirm": "limite à confirmer",
        "minimal_ok": "Section minimale conforme retenue",
        "thermal_low": "Thermique insuffisante",
        "candidate_ok": "Candidat conforme",
        "alt_validation": "Validation BE requise",
        "alt_strong": "Validation renforcée",
        "be_note": "Note BE : ce rapport constitue une pi\u00e8ce de justification du dimensionnement des conducteurs. Il doit \u00eatre rapproch\u00e9 des plans d\u2019ex\u00e9cution, fiches fabricant, conditions r\u00e9elles de pose et contraintes chantier avant validation finale.",
    }


def _h110zzi_v1n_status(value: _h110zzi_v1n_Any, lang: str) -> str:
    text = _h110zzi_v1n_clean(value, "").upper()
    t = _h110zzi_v1n_translate(lang)
    if text in {"PASS", "OK", "COMPLIANT", "CONFORME", "VALID", "VERIFIED"}:
        return t["compliant"]
    if text in {"FAIL", "KO", "NON_COMPLIANT", "NON CONFORME", "ERROR"}:
        return t["non_compliant"]
    return _h110zzi_v1n_clean(value, t["compliant"])


def _h110zzi_v1n_table(data: list[list[_h110zzi_v1n_Any]], widths: list[int] | None = None, font_size: float = 7.4):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, Table, TableStyle

    p = ParagraphStyle("v1n_table", fontName="Helvetica", fontSize=font_size, leading=font_size + 2.0, textColor=colors.HexColor("#243044"))
    ph = ParagraphStyle("v1n_table_h", parent=p, fontName="Helvetica-Bold", textColor=colors.white)
    rows = []
    for ri, row in enumerate(data):
        rows.append([Paragraph(_h110zzi_v1n_clean(c), ph if ri == 0 else p) for c in row])
    table = Table(rows, colWidths=widths, hAlign="LEFT", repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F1B2D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C7D0DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def _h110zzi_v1n_extract(payload: dict) -> tuple[dict, dict, dict, dict]:
    payload = _h110zzi_v1n_dict(payload)
    metadata = _h110zzi_v1n_dict(payload.get("metadata") or payload.get("report_metadata"))
    logos = _h110zzi_v1n_dict(payload.get("logos"))
    result = _h110zzi_v1n_dict(payload.get("results") or payload.get("result") or payload.get("data"))
    form_data = _h110zzi_v1n_dict(payload.get("formData") or payload.get("form_data") or metadata.get("formData") or metadata.get("form_data"))
    if not form_data:
        form_data = _h110zzi_v1n_dict(result.get("input_payload") or result.get("request") or result.get("payload"))
    return metadata, logos, result, form_data


def _h110zzi_v1n_result_sources(result: dict) -> tuple[dict, dict, dict, dict]:
    selected = _h110zzi_v1n_dict(result.get("selected_cable"))
    optimized = _h110zzi_v1n_dict(result.get("optimized_cable"))
    selected_nested = _h110zzi_v1n_dict(optimized.get("selected"))
    contract = _h110zzi_v1n_dict(result.get("h110zt_section_contract") or result.get("section_contract") or result.get("canonical_section_contract"))
    return selected, optimized, selected_nested, contract


def _h110zzi_v1n_build_pdf(payload: dict) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    metadata, logos, result, form_data = _h110zzi_v1n_extract(payload)
    selected, optimized, selected_nested, contract = _h110zzi_v1n_result_sources(result)
    pack = {"root": result, "form": form_data, "selected": selected, "optimized": optimized, "nested": selected_nested, "contract": contract}

    # CABLE_ONLY_FINAL_SURFACE_V3C
    study_scope = str(
        _h110zzi_v1n_get(
            pack,
            "root.study_scope",
            "form.study_scope",
        )
        or "cable_only"
    ).strip().lower()

    if study_scope not in {
        "cable_only",
        "cable_with_protection",
    }:
        study_scope = "cable_only"

    report_profile = (
        "CABLE_SIZING_ONLY"
        if study_scope == "cable_only"
        else "CABLE_AND_PROTECTION"
    )

    is_cable_only = (
        report_profile ==
        "CABLE_SIZING_ONLY"
    )


    language_value = str(metadata.get("language") or metadata.get("report_language") or payload.get("language") or "fr").lower()
    lang = "en" if language_value.startswith("en") or "english" in language_value or "anglais" in language_value else "fr"
    t = _h110zzi_v1n_translate(lang)

    report_title = _h110zzi_v1n_clean(metadata.get("report_title"), t["title"])

    scope_label = (
        "Dimensionnement c\u00e2ble uniquement"
        if (
            is_cable_only
            and lang == "fr"
        )
        else (
            "Cable sizing only"
            if is_cable_only
            else (
                "C\u00e2ble + protections"
                if lang == "fr"
                else "Cable + protection"
            )
        )
    )

    if (
        scope_label.lower()
        not in report_title.lower()
    ):
        report_title = (
            f"{report_title} \u2014 {scope_label}"
        )

    project_name = _h110zzi_v1n_clean(metadata.get("project_name"), "Projet non renseigné" if lang == "fr" else "Unspecified project")
    site_name = _h110zzi_v1n_clean(metadata.get("site_name"), "-")
    reference = _h110zzi_v1n_clean(metadata.get("reference"), "-")
    report_date = _h110zzi_v1n_clean(metadata.get("report_date"), _h110zzi_v1n_datetime.now().strftime("%Y-%m-%d"))
    study_company = _h110zzi_v1n_clean(metadata.get("study_company"), "-")
    client_company = _h110zzi_v1n_clean(metadata.get("client_company"), "-")
    prepared_by = _h110zzi_v1n_clean(metadata.get("prepared_by"), "-")

    current_type = _h110zzi_v1n_get(pack, "form.current_type", "root.current_type") or "AC"
    system_type = _h110zzi_v1n_get(pack, "form.system_type", "root.system_type") or "three_phase"
    input_mode = _h110zzi_v1n_get(pack, "form.input_mode", "root.input_mode") or ""
    power_kva = _h110zzi_v1n_get(pack, "form.power_kva", "form.power_kVA", "root.power_kva", "root.apparent_power_kva")
    power_kw = _h110zzi_v1n_get(pack, "form.power_kw", "root.power_kw", "root.active_power_kw")
    current_a_input = _h110zzi_v1n_get(pack, "form.current_a", "root.current_a")
    voltage = _h110zzi_v1n_get(pack, "form.voltage", "form.voltage_v", "form.nominal_voltage_v", "root.voltage", "root.voltage_v")
    length_m = _h110zzi_v1n_get(pack, "form.length_m", "form.cable_length_m", "root.length_m", "root.cable_length_m")
    material = _h110zzi_v1n_get(pack, "form.conductor_material", "root.conductor_material", "selected.conductor_material")
    insulation = _h110zzi_v1n_get(pack, "form.insulation_type", "root.insulation_type", "selected.insulation_type")
    install = _h110zzi_v1n_get(pack, "form.installation_method", "root.installation_method", "selected.installation_method")
    temp = _h110zzi_v1n_get(pack, "form.ambient_temperature", "form.ambient_temperature_c", "root.ambient_temperature_c")
    grouping = _h110zzi_v1n_get(pack, "form.grouping_circuits", "form.grouped_circuits", "root.grouped_circuits")
    future_margin = _h110zzi_v1n_get(pack, "form.future_margin_percent", "form.future_margin", "root.future_margin_percent")
    neutral = _h110zzi_v1n_get(pack, "form.neutral_present", "root.neutral_present")
    earthing = _h110zzi_v1n_get(pack, "form.earthing_system", "root.earthing_system")
    env = _h110zzi_v1n_get(pack, "form.environment", "root.environment")
    equipment = _h110zzi_v1n_get(pack, "form.equipment_type", "root.equipment_type")
    load_behavior = _h110zzi_v1n_get(pack, "form.load_behavior", "root.load_behavior")
    du_limit = _h110zzi_v1n_get(pack, "form.max_voltage_drop_percent", "form.voltage_drop_limit_percent", "root.max_voltage_drop_percent")

    ib = _h110zzi_v1n_get(pack, "contract.ib_a", "contract.design_current_a", "selected.ib_a", "selected.design_current_a", "optimized.ib_a", "nested.ib_a", "root.design_current_a", "root.required_current_with_margin_a")
    iz = _h110zzi_v1n_get(pack, "contract.iz_total_a", "contract.corrected_ampacity_total_a", "selected.iz_total_a", "selected.corrected_ampacity_total_a", "selected.ampacity_a", "optimized.iz_total_a", "nested.corrected_ampacity_total_a")
    section = _h110zzi_v1n_get(pack, "contract.section_mm2", "contract.section_per_cable_mm2", "selected.section_mm2", "optimized.section_mm2", "nested.section_mm2")
    parallel = _h110zzi_v1n_get(pack, "contract.parallel_cables", "contract.parallel_count", "selected.parallel_cables", "selected.parallel_count", "optimized.parallel_cables", "nested.parallel_cables") or 1
    vdrop = _h110zzi_v1n_get(pack, "contract.voltage_drop_percent", "selected.voltage_drop_percent", "optimized.voltage_drop_percent", "nested.voltage_drop_percent")
    margin = _h110zzi_v1n_get(pack, "contract.thermal_margin_percent", "contract.margin_percent", "selected.thermal_margin_percent", "selected.ampacity_margin_percent", "optimized.thermal_margin_percent", "nested.thermal_margin_percent")
    if margin is None:
        n_ib, n_iz = _h110zzi_v1n_num(ib), _h110zzi_v1n_num(iz)
        if n_ib and n_iz is not None:
            margin = ((n_iz - n_ib) / n_ib) * 100
    status = _h110zzi_v1n_status(_h110zzi_v1n_get(pack, "contract.status", "selected.status", "root.status", "root.cable_status") or "PASS", lang)
    composition = _h110zzi_v1n_get(pack, "contract.composition_display", "contract.composition", "selected.composition_display", "selected.cable_composition_display", "optimized.composition_display", "nested.composition_display") or f"1 circuit : 3 × 1C × {_h110zzi_v1n_fmt(section, 'mm²')} Cu XLPE (3P)"

    buffer = _h110zzi_v1n_io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=15*mm, leftMargin=15*mm, topMargin=12*mm, bottomMargin=12*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="V1NTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=23, textColor=colors.HexColor("#101827"), spaceAfter=7))
    styles.add(ParagraphStyle(name="V1NH1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=12.5, leading=15, textColor=colors.HexColor("#101827"), spaceBefore=7, spaceAfter=4))
    styles.add(ParagraphStyle(name="V1NH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=colors.HexColor("#1E3A8A"), spaceBefore=5, spaceAfter=3))
    styles.add(ParagraphStyle(name="V1NBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.9, leading=9.7, textColor=colors.HexColor("#334155")))
    styles.add(ParagraphStyle(name="V1NSmall", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.0, leading=8.5, textColor=colors.HexColor("#475569")))
    story = []

    logo_paths = []
    cells = []
    for raw, fallback in [(logos.get("study_company_logo_data_url"), study_company), (logos.get("client_logo_data_url"), client_company)]:
        lp = _h110zzi_v1n_logo_path(raw)
        logo_paths.append(lp)
        if lp:
            try:
                cells.append(Image(lp, width=28*mm, height=15*mm, kind="proportional"))
            except Exception:
                cells.append(Paragraph(f"<b>{fallback}</b>", styles["V1NBody"]))
        else:
            cells.append(Paragraph(f"<b>{fallback}</b>", styles["V1NBody"]))
    header = Table([[cells[0], Paragraph(f"<b>{report_title}</b><br/>{project_name}<br/>{reference}", styles["V1NBody"]), cells[1]]], colWidths=[35*mm, 105*mm, 35*mm])
    header.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(header)
    story.append(Spacer(1, 7))
    story.append(Paragraph(report_title, styles["V1NTitle"]))
    story.append(Paragraph(t["subtitle"], styles["V1NBody"]))
    story.append(_h110zzi_v1n_table([
        [t["field"], t["value"], t["field"], t["value"]],
        [t["project"], project_name, t["site"], site_name],
        [t["reference"], reference, t["date"], report_date],
        [t["study_company"], study_company, t["client_company"], client_company],
        [t["prepared_by"], prepared_by, t["language"], t["lang_value"]],
    ], [31*mm, 63*mm, 32*mm, 49*mm]))

    story.append(Paragraph(t["inputs_title"], styles["V1NH1"]))
    story.append(Paragraph(t["inputs_note"], styles["V1NBody"]))
    current_map = {"ac": "AC", "dc": "DC"}
    system_map = {"three_phase": "Triphasé" if lang == "fr" else "Three-phase", "single_phase": "Monophasé" if lang == "fr" else "Single-phase", "dc": "DC"}
    input_map = {"kva": "Puissance apparente (kVA)" if lang == "fr" else "Apparent power (kVA)", "kw": "Puissance active (kW)" if lang == "fr" else "Active power (kW)", "current": "Courant imposé" if lang == "fr" else "Specified current"}
    install_map = {"perforated_tray": "Chemin de câbles perforé" if lang == "fr" else "Perforated cable tray", "cable_tray": "Chemin de câbles" if lang == "fr" else "Cable tray", "conduit": "Conduit", "buried": "Enterré" if lang == "fr" else "Buried", "free_air": "Air libre" if lang == "fr" else "Free air"}
    mat_map = {"cu": "Cuivre" if lang == "fr" else "Copper", "copper": "Cuivre" if lang == "fr" else "Copper", "al": "Aluminium", "aluminum": "Aluminium"}
    env_map = {"data_center": "Centre de données" if lang == "fr" else "Data center"}
    equip_map = {"ups": "Onduleur / UPS" if lang == "fr" else "UPS", "motor": "Moteur" if lang == "fr" else "Motor"}
    load_map = {"linear": "Linéaire" if lang == "fr" else "Linear", "non_linear": "Non linéaire" if lang == "fr" else "Non-linear"}
    input_rows = [[t["field"], t["value"]]]
    def add_input(label: str, value: _h110zzi_v1n_Any, unit: str = "", mapper: dict | None = None, boolish: bool = False):
        if value in (None, ""):
            return
        val = _h110zzi_v1n_bool_yes(value, lang) if boolish else (_h110zzi_v1n_map(value, mapper or {}) if mapper else _h110zzi_v1n_clean(value))
        if unit and _h110zzi_v1n_num(value) is not None:
            val = _h110zzi_v1n_fmt(value, unit)
        input_rows.append([label, val])
    add_input("Type de courant" if lang == "fr" else "Current type", current_type, mapper=current_map)
    add_input("Système" if lang == "fr" else "System", system_type, mapper=system_map)
    add_input("Mode de saisie" if lang == "fr" else "Input mode", input_mode, mapper=input_map)
    add_input("Puissance apparente" if lang == "fr" else "Apparent power", power_kva, "kVA")
    add_input("Puissance active" if lang == "fr" else "Active power", power_kw, "kW")
    add_input("Courant saisi" if lang == "fr" else "Input current", current_a_input, "A")
    add_input("Tension" if lang == "fr" else "Voltage", voltage, "V")
    add_input("Longueur du câble" if lang == "fr" else "Cable length", length_m, "m")
    add_input("Matériau conducteur" if lang == "fr" else "Conductor material", material, mapper=mat_map)
    add_input("Isolation", insulation)
    add_input("Mode de pose" if lang == "fr" else "Installation method", install, mapper=install_map)
    add_input("Température ambiante" if lang == "fr" else "Ambient temperature", temp, "°C")
    add_input("Circuits groupés" if lang == "fr" else "Grouped circuits", grouping)
    add_input("Marge d'évolution additionnelle" if lang == "fr" else "Additional future margin", future_margin, "%")
    add_input("Neutre présent" if lang == "fr" else "Neutral present", neutral, boolish=True)
    add_input("Schéma de liaison à la terre" if lang == "fr" else "Earthing system", earthing)
    add_input("Environnement" if lang == "fr" else "Environment", env, mapper=env_map)
    add_input("Équipement alimenté" if lang == "fr" else "Supplied equipment", equipment, mapper=equip_map)
    add_input("Comportement de charge" if lang == "fr" else "Load behaviour", load_behavior, mapper=load_map)
    story.append(_h110zzi_v1n_table(input_rows, [58*mm, 117*mm]))

    story.append(Paragraph(t["calc_title"], styles["V1NH1"]))
    story.append(Paragraph(t["calc_note"], styles["V1NBody"]))
    sqrt3 = "√3" if lang == "fr" else "sqrt(3)"
    formula_base = "Formula selected according to input mode and network type."
    if str(input_mode).lower() == "kva" and _h110zzi_v1n_num(power_kva) is not None and _h110zzi_v1n_num(voltage) is not None:
        formula_base = f"Ib = (S × 1000) / ({sqrt3} × U) = ({_h110zzi_v1n_fmt(power_kva, 'kVA')} × 1000) / ({sqrt3} × {_h110zzi_v1n_fmt(voltage, 'V')})"
    elif str(input_mode).lower() == "kw" and _h110zzi_v1n_num(power_kw) is not None and _h110zzi_v1n_num(voltage) is not None:
        pf = _h110zzi_v1n_get(pack, "form.power_factor", "root.power_factor") or "cosφ"
        formula_base = f"Ib = (P × 1000) / ({sqrt3} × U × cosφ) = ({_h110zzi_v1n_fmt(power_kw, 'kW')} × 1000) / ({sqrt3} × {_h110zzi_v1n_fmt(voltage, 'V')} × {pf})"
    elif str(input_mode).lower() in {"current", "current_a"}:
        formula_base = "Ib = current specified by the user" if lang == "en" else "Ib = courant directement renseigné par l'utilisateur"
    cf = _h110zzi_v1n_dict(result.get("correction_factors") or selected.get("correction_factors") or contract.get("correction_factors"))
    k_parts = []
    for key, label in [("K1", "K1 (pose)"), ("K2", "K2 (groupement)" if lang == "fr" else "K2 (grouping)"), ("K3", "K3 (température)" if lang == "fr" else "K3 (temperature)"), ("Kn", "Kn (neutre/harmoniques)" if lang == "fr" else "Kn (neutral/harmonics)"), ("Ks", "Ks (service)"), ("K_final", "K total"), ("global_correction_factor", "K total")]:
        val = cf.get(key) if key in cf else result.get(key)
        if val not in (None, ""):
            k_parts.append(f"{label} = {_h110zzi_v1n_clean(val)}")
    if not k_parts:
        k_parts = ["K total = -"]
    du_limit_text = _h110zzi_v1n_fmt(du_limit, "%") if _h110zzi_v1n_num(du_limit) is not None else t["limit_confirm"]
    calc_rows = [[t["step"], t["formula"], t["result"]],
        [t["base_current"], formula_base, _h110zzi_v1n_fmt(ib, "A")],
        [t["design_current"], "Ib = base current increased by additional future margin when applicable." if lang == "en" else "Ib = courant de base majoré par la marge d'évolution additionnelle si applicable.", _h110zzi_v1n_fmt(ib, "A")],
        [t["k_factors"], "K = product of applicable coefficients." if lang == "en" else "K = produit des coefficients applicables.", "; ".join(k_parts)],
        [t["corrected_ampacity"], f"Iz corrected = table Iz × K total × parallel count = {_h110zzi_v1n_fmt(iz, 'A')}", _h110zzi_v1n_fmt(iz, "A")],
        [t["thermal_margin"], f"Margin = (Iz - Ib) / Ib × 100 = ({_h110zzi_v1n_fmt(iz, 'A')} - {_h110zzi_v1n_fmt(ib, 'A')}) / {_h110zzi_v1n_fmt(ib, 'A')} × 100", _h110zzi_v1n_fmt(margin, "%")],
        [t["voltage_drop"], f"ΔU% determined with L = {_h110zzi_v1n_fmt(length_m, 'm')}, Ib = {_h110zzi_v1n_fmt(ib, 'A')}, S = {_h110zzi_v1n_fmt(section, 'mm²')}", _h110zzi_v1n_fmt(vdrop, "%")],
        [t["selection_rule"], f"Iz ≥ Ib and ΔU ≤ {du_limit_text}; " + ("minimum compliant section preferred." if lang == "en" else "section minimale conforme privilégiée."), status],
    ]
    story.append(_h110zzi_v1n_table(calc_rows, [41*mm, 93*mm, 41*mm], font_size=7.2))

    result_block = []
    result_block.append(Paragraph(t["result_title"], styles["V1NH1"]))
    result_rows = [[t["field"], t["value"]],
        [t["solution"], _h110zzi_v1n_clean(composition)],
        [t["section"], _h110zzi_v1n_fmt(section, "mm²")],
        [t["parallel"], _h110zzi_v1n_fmt(parallel, "", 0)],
        [t["ib"], _h110zzi_v1n_fmt(ib, "A")],
        [t["iz"], _h110zzi_v1n_fmt(iz, "A")],
        [t["thermal_margin"], _h110zzi_v1n_fmt(margin, "%")],
        [t["voltage_drop"], _h110zzi_v1n_fmt(vdrop, "%")],
        [t["status"], status],
        [t["selection_reason"], "The selected section is the first candidate satisfying Iz ≥ Ib and ΔU limit with declared assumptions." if lang == "en" else "La section retenue est le premier candidat vérifiant simultanément Iz ≥ Ib et ∆U ≤ limite avec les hypothèses déclarées."],
    ]
    result_block.append(_h110zzi_v1n_table(result_rows, [58*mm, 117*mm]))
    story.append(KeepTogether(result_block))

    story.append(Paragraph(t["matrix_title"], styles["V1NH2"]))
    story.append(Paragraph(t["matrix_note"], styles["V1NSmall"]))
    options = _h110zzi_v1n_list(result.get("h110zzg_options_analytics") or result.get("evaluated_options") or _h110zzi_v1n_dict(result.get("comparative_analysis")).get("top_options"))
    rows_all = []
    selected_index = None
    for item in options:
        if not isinstance(item, dict):
            continue
        sec = _h110zzi_v1n_num(item.get("section_mm2") or item.get("section"))
        izo = _h110zzi_v1n_num(item.get("iz_total_a") or item.get("iz_a") or item.get("corrected_ampacity_total_a") or item.get("corrected_ampacity_a") or item.get("ampacity_a"))
        du = _h110zzi_v1n_num(item.get("voltage_drop_percent") or item.get("du_percent") or item.get("voltage_drop_pct"))
        mo = _h110zzi_v1n_num(item.get("thermal_margin_percent") or item.get("ampacity_margin_percent") or item.get("margin_percent"))
        selected_flag = bool(item.get("selected")) or (sec is not None and _h110zzi_v1n_num(section) == sec)
        crit = t["minimal_ok"] if selected_flag else (t["thermal_low"] if mo is not None and mo < 0 else t["candidate_ok"])
        rows_all.append([sec, _h110zzi_v1n_fmt(sec, "mm²"), _h110zzi_v1n_fmt(izo, "A"), _h110zzi_v1n_fmt(du, "%"), _h110zzi_v1n_fmt(mo, "%"), crit, t["yes"] if selected_flag else "-"])
        if selected_flag:
            selected_index = len(rows_all) - 1
    if selected_index is None and rows_all:
        selected_index = min(range(len(rows_all)), key=lambda i: abs((rows_all[i][0] or 0) - (_h110zzi_v1n_num(section) or 0)))
    if selected_index is not None:
        start, end = max(0, selected_index - 4), min(len(rows_all), selected_index + 4)
        rows_show = rows_all[start:end]
    else:
        rows_show = rows_all[:8]
    matrix_rows = [[t["candidate"], "Iz", "∆U", "Marge" if lang == "fr" else "Margin", t["criterion"], t["selected"]]]
    matrix_rows.extend([r[1:] for r in rows_show] or [["-", "-", "-", "-", "-", "-"]])
    story.append(_h110zzi_v1n_table(matrix_rows, [24*mm, 24*mm, 20*mm, 22*mm, 62*mm, 23*mm], font_size=7.0))

    alts = _h110zzi_v1n_list(result.get("be_multicable_solutions") or result.get("engineering_parallel_alternatives") or result.get("parallel_alternatives"))
    clean_alts = []
    selected_parallel = _h110zzi_v1n_num(parallel) or 1
    selected_section = _h110zzi_v1n_num(section) or 0
    for item in alts:
        if not isinstance(item, dict):
            continue
        pc = _h110zzi_v1n_num(item.get("parallel_cables") or item.get("parallel_count"))
        spc = _h110zzi_v1n_num(item.get("section_per_cable_mm2") or item.get("section_mm2"))
        iz_alt = _h110zzi_v1n_num(item.get("iz_total_a") or item.get("iz_a"))
        if pc is None:
            label = str(item.get("display_label") or item.get("composition_display") or item.get("composition") or "")
            m = _h110zzi_v1n_re.search(r"(\d+)\s*c", label, _h110zzi_v1n_re.I) or _h110zzi_v1n_re.search(r"(\d+)\s*(?:câbles|cables)", label, _h110zzi_v1n_re.I)
            pc = float(m.group(1)) if m else None
        if spc is None or iz_alt is None:
            continue
        if pc and pc >= 4 and spc >= selected_section:
            continue
        margin_alt = ((iz_alt - (_h110zzi_v1n_num(ib) or 0)) / (_h110zzi_v1n_num(ib) or 1)) * 100
        label = item.get("display_label") or item.get("composition_display") or item.get("composition") or (f"{int(pc or 1)} câbles en parallèle par phase · {_h110zzi_v1n_fmt(spc, 'mm²')} par câble" if lang == "fr" else f"{int(pc or 1)} parallel cables per phase · {_h110zzi_v1n_fmt(spc, 'mm²')} per cable")
        clean_alts.append((pc or 99, spc, [
            _h110zzi_v1n_clean(label), _h110zzi_v1n_fmt(spc, "mm²"), _h110zzi_v1n_fmt((pc or 1) * spc, "mm²"), _h110zzi_v1n_fmt(iz_alt, "A"), _h110zzi_v1n_fmt(margin_alt, "%"), _h110zzi_v1n_fmt(item.get("voltage_drop_percent"), "%"), t["alt_strong"] if margin_alt < 10 else t["alt_validation"]
        ]))
    clean_alts.sort(key=lambda x: (x[0], x[1]))
    if clean_alts:
        story.append(Paragraph(t["alt_title"], styles["V1NH2"]))
        alt_rows = [[t["config"], "Section/câble" if lang == "fr" else "Section/cable", t["total_phase"], "Iz", "Marge" if lang == "fr" else "Margin", "∆U", t["status"]]]
        alt_rows.extend([x[2] for x in clean_alts[:4]])
        story.append(_h110zzi_v1n_table(alt_rows, [45*mm, 23*mm, 26*mm, 22*mm, 22*mm, 18*mm, 30*mm], font_size=6.8))

    # NEW V1N: normative/technical references considered by the engine and scope.
    story.append(Paragraph(t["refs_title"], styles["V1NH1"]))
    story.append(Paragraph(t["refs_note"], styles["V1NSmall"]))
    selection_letter = _h110zzi_v1n_get(pack, "root.ampacity_table_selection_letter", "root.selection_letter", "selected.selection_letter", "contract.selection_letter")
    table_source = _h110zzi_v1n_get(pack, "root.ampacity_table_source", "root.source_table", "root.table_source", "selected.source_table", "contract.source_table")
    k_summary = "; ".join(k_parts)

    harmonic_mode = str(
        _h110zzi_v1n_get(
            pack,
            "root.harmonic_analysis.mode",
            "form.harmonic_data_mode",
        )
        or ""
    ).strip().lower()

    harmonic_thdi = _h110zzi_v1n_get(
        pack,
        "root.thdi_percent",
        "form.thdi_percent",
    )

    harmonic_thdv = _h110zzi_v1n_get(
        pack,
        "root.thdv_percent",
        "form.thdv_percent",
    )

    harmonic_order = _h110zzi_v1n_get(
        pack,
        "root.harmonic_analysis.dominant_harmonic_order",
        "root.dominant_harmonic_order",
    )

    harmonic_amplitude = _h110zzi_v1n_get(
        pack,
        "root.harmonic_analysis.dominant_harmonic_percent",
        "root.dominant_harmonic_percent",
    )

    harmonic_frequency = _h110zzi_v1n_get(
        pack,
        "root.harmonic_analysis.dominant_harmonic_frequency_hz",
        "root.dominant_harmonic_frequency_hz",
    )

    harmonic_spectrum_raw = _h110zzi_v1n_get(
        pack,
        "root.harmonic_analysis.spectrum",
        "root.harmonic_spectrum_percent",
        "form.harmonic_spectrum_percent",
    )

    harmonic_spectrum = (
        harmonic_spectrum_raw
        if isinstance(
            harmonic_spectrum_raw,
            list,
        )
        else []
    )

    harmonic_parts = []

    if (
        _h110zzi_v1n_num(
            harmonic_thdi
        )
        is not None
    ):
        harmonic_parts.append(
            f"THDi = {_h110zzi_v1n_fmt(harmonic_thdi, '%')}"
        )

    if (
        _h110zzi_v1n_num(
            harmonic_thdv
        )
        is not None
    ):
        harmonic_parts.append(
            f"THDv = {_h110zzi_v1n_fmt(harmonic_thdv, '%')}"
        )

    if (
        _h110zzi_v1n_num(
            harmonic_order
        )
        is not None
    ):

        dominant_text = (
            f"H{int(_h110zzi_v1n_num(harmonic_order))}"
        )

        if (
            _h110zzi_v1n_num(
                harmonic_amplitude
            )
            is not None
        ):
            dominant_text += (
                f" = {_h110zzi_v1n_fmt(harmonic_amplitude, '%')}"
            )

        if (
            _h110zzi_v1n_num(
                harmonic_frequency
            )
            is not None
        ):
            dominant_text += (
                f" ({_h110zzi_v1n_fmt(harmonic_frequency, 'Hz')})"
            )

        harmonic_parts.append(
            (
                "Harmonique dominante : "
                if lang == "fr"
                else "Dominant harmonic: "
            )
            + dominant_text
        )

    spectrum_parts = []

    for point in harmonic_spectrum:

        if not isinstance(
            point,
            dict,
        ):
            continue

        order = _h110zzi_v1n_num(
            point.get("order")
        )

        amplitude = _h110zzi_v1n_num(
            point.get(
                "amplitude_percent"
            )
        )

        if (
            order is None
            or amplitude is None
        ):
            continue

        spectrum_parts.append(
            f"H{int(order)}={_h110zzi_v1n_fmt(amplitude, '%')}"
        )

    if spectrum_parts:
        harmonic_parts.append(
            (
                "Spectre : "
                if lang == "fr"
                else "Spectrum: "
            )
            + ", ".join(
                spectrum_parts[:12]
            )
        )

    harmonic_summary = " | ".join(
        harmonic_parts
    )

    if lang == "en":
        refs_rows = [[t["ref_family"], t["taken_into_account"], t["limit_scope"]],
            ["IEC 60364-5-52 / NF C 15-100 principles", "Low-voltage cable-sizing logic: load current, installation method, admissible current, correction factors and voltage-drop check.", "The applicable national edition, project specification and client requirements must be confirmed before execution."],
            ["Admissible-current reference used for sizing", f"Installation method, conductor material, insulation and correction factors are used in the sizing calculation. Selection letter: {_h110zzi_v1n_clean(selection_letter, 'to be confirmed')}. Table/source: {_h110zzi_v1n_clean(table_source, 'calculation source')}. K summary: {k_summary}.", "The report remains a calculation aid; manufacturer data sheets and actual installation conditions prevail for final validation."],
            ["Voltage-drop engineering check", f"The report checks ΔU = {_h110zzi_v1n_fmt(vdrop, '%')} against a limit shown as {du_limit_text}.", "If the project limit is not explicitly entered, the reviewer must record the adopted limit according to circuit use and client standard."],
            ["Manufacturer documentation", "Cable/accessory manufacturer data are required for ampacity confirmation, terminals, lugs, glands, bending radius and installation constraints.", "The PDF must not be used alone as a final execution approval."],
        ]
    else:
        refs_rows = [[t["ref_family"], t["taken_into_account"], t["limit_scope"]],
            ["Principes IEC 60364-5-52 / NF C 15-100", "Logique de dimensionnement BT : courant d'emploi, mode de pose, intensité admissible, facteurs de correction et contrôle de chute de tension.", "L'édition nationale applicable, le CCTP/projet et les exigences client doivent être confirmés avant exécution."],
            ["Table d'intensité admissible représentée dans le moteur", f"Le mode de pose, le matériau conducteur, l'isolation et les facteurs de correction sont utilisés par la chaîne de calcul. Lettre de sélection : {_h110zzi_v1n_clean(selection_letter, 'à confirmer')}. Table/source : {_h110zzi_v1n_clean(table_source, 'source de calcul')}. Synthèse K : {k_summary}.", "Le rapport reste une aide au calcul ; les fiches fabricant et les conditions réelles de pose priment pour la validation finale."],
            ["Contrôle d'ingénierie de la chute de tension", f"Le rapport contrôle ∆U = {_h110zzi_v1n_fmt(vdrop, '%')} par rapport à une limite indiquée comme {du_limit_text}.", "Si la limite projet n'est pas explicitement saisie, le reviewer doit consigner la limite retenue selon l'usage du circuit et le standard client."],
            ["Documentation fabricant", "Les fiches fabricant câble/accessoires sont requises pour confirmer ampacité, terminaux, cosses, presse-étoupes, rayon de courbure et contraintes de pose.", "Le PDF ne doit pas être utilisé seul comme validation finale d'exécution."],
        ]

    if is_cable_only:
        refs_rows.append([
            (
                "P\u00e9rim\u00e8tre de l'\u00e9tude"
                if lang == "fr"
                else "Study scope"
            ),
            (
                "Dimensionnement c\u00e2ble uniquement : courant, ampacit\u00e9, facteurs de correction, chute de tension, marge thermique, neutre/harmoniques et alternatives."
                if lang == "fr"
                else "Cable sizing only: current, ampacity, correction factors, voltage drop, thermal margin, neutral/harmonics and alternatives."
            ),
            (
                "Les \u00e9tudes d'appareillage et de coordination ne sont pas couvertes par cette \u00e9dition."
                if lang == "fr"
                else "Equipment selection and coordination studies are outside this report edition."
            ),
        ])

    else:
        refs_rows.append([
            (
                "Protection, court-circuit et s\u00e9lectivit\u00e9"
                if lang == "fr"
                else "Protection, short-circuit and selectivity"
            ),
            (
                "V\u00e9rifier surcharge, court-circuit minimal/maximal, pouvoir de coupure, s\u00e9lectivit\u00e9 et tenue thermique."
                if lang == "fr"
                else "Verify overload, minimum/maximum short-circuit, breaking capacity, selectivity and thermal withstand."
            ),
            (
                "Compl\u00e9ter avec les courbes fabricant et l'\u00e9tude de coordination du projet."
                if lang == "fr"
                else "Complete with manufacturer curves and the project coordination study."
            ),
        ])

    if harmonic_summary:
        refs_rows.append([
            (
                "Analyse harmonique"
                if lang == "fr"
                else "Harmonic analysis"
            ),
            harmonic_summary,
            (
                "Interpr\u00e9tation fond\u00e9e sur les donn\u00e9es harmoniques disponibles ; confirmer les conditions r\u00e9elles de charge et de mesure."
                if lang == "fr"
                else "Interpretation based on available harmonic data; confirm actual loading and measurement conditions."
            ),
        ])

    story.append(_h110zzi_v1n_table(refs_rows, [42*mm, 75*mm, 58*mm], font_size=6.65))

    story.append(Paragraph(t["reco_title"], styles["V1NH1"]))
    reco = [[t["priority"], t["recommendation"], t["justification"]]]
    if _h110zzi_v1n_num(future_margin) == 0:
        reco.append([t["high"], "Confirmer que la charge renseignée correspond à la charge maximale de dimensionnement." if lang == "fr" else "Confirm that the entered load corresponds to the maximum sizing load.", "La marge d'évolution additionnelle est nulle. Vérifier que la puissance ou le courant saisi représente la charge maximale prévue, la puissance nominale/maximale de l'équipement ou le courant maximal constructeur. Si la valeur correspond seulement à la charge actuelle, prévoir une marge d'évolution adaptée afin d'éviter un sous-dimensionnement futur du câble." if lang == "fr" else "The additional future margin is zero. Confirm that the entered power/current represents the planned maximum load, equipment rated/maximum power, or manufacturer maximum current. If the entered value is only the current load, apply an appropriate future margin to avoid future undersizing."])
    if _h110zzi_v1n_num(du_limit) is None:
        reco.append([t["high"], "Confirmer la limite admissible de chute de tension retenue." if lang == "fr" else "Confirm the admissible voltage-drop limit.", "La règle de sélection vérifie la chute de tension, mais la limite admissible n'est pas explicitement renseignée dans les données utilisateur du rapport. Consigner la limite retenue selon l'usage du circuit, le site et les exigences du client." if lang == "fr" else "The selection rule checks voltage drop, but the admissible limit is not explicitly entered in the report input data. Record the adopted limit according to circuit use, site conditions and client requirements."])
    if _h110zzi_v1n_bool_yes(neutral, "en") == "Yes" and "N" not in str(composition).upper():
        reco.append([t["high"], "Clarifier le traitement du conducteur neutre." if lang == "fr" else "Clarify neutral conductor treatment.", "Le formulaire indique un neutre présent alors que la solution affichée ne montre pas explicitement le conducteur N. Confirmer si le neutre doit être dimensionné séparément, surtout en présence de charges non linéaires ou d'harmoniques." if lang == "fr" else "The form indicates that a neutral is present while the displayed solution does not explicitly show conductor N. Confirm whether the neutral must be sized separately, especially with non-linear loads or harmonics."])
    reco.extend([
        [t["high"], "Valider les conditions réelles de pose avant exécution." if lang == "fr" else "Validate actual installation conditions before execution.", f"Contrôler cheminement, ventilation, proximité d'autres circuits, température, groupement et méthode de pose déclarée ({_h110zzi_v1n_map(install, install_map)})." if lang == "fr" else f"Check routing, ventilation, proximity to other circuits, temperature, grouping and declared installation method ({_h110zzi_v1n_map(install, install_map)})."],
        [t["high"], "Joindre les fiches fabricant du câble retenu et des accessoires." if lang == "fr" else "Attach manufacturer data sheets for selected cable and accessories.", "Confirmer intensité admissible, rayon de courbure, cosses, borniers, presse-étoupes, serrage et compatibilité matériau/isolation." if lang == "fr" else "Confirm ampacity, bending radius, lugs, terminals, glands, tightening and material/insulation compatibility."],
        [t["medium"], "Conserver les hypothèses de calcul dans le dossier d'étude." if lang == "fr" else "Keep calculation assumptions in the engineering file.", f"Ib = {_h110zzi_v1n_fmt(ib, 'A')}, Iz = {_h110zzi_v1n_fmt(iz, 'A')}, marge = {_h110zzi_v1n_fmt(margin, '%')}, ∆U = {_h110zzi_v1n_fmt(vdrop, '%')}"],
        [t["normal"], "Contrôler le respect chantier après pose." if lang == "fr" else "Check site compliance after installation.", "Une dégradation de pose, ventilation ou groupement peut réduire l'Iz réel et annuler la marge thermique." if lang == "fr" else "Degraded installation, ventilation or grouping can reduce actual Iz and cancel the thermal margin."],
        [t["medium"], "Si une alternative multi-câbles est retenue, faire une note spécifique." if lang == "fr" else "If a multi-cable alternative is selected, issue a specific note.", "Imposer longueurs identiques, même cheminement, équilibrage des courants, repérage, terminaux adaptés et contrôle thermographique après mise en service." if lang == "fr" else "Require identical lengths, same route, current balancing, identification, suitable terminals and thermographic inspection after commissioning."],
    ])

    if is_cable_only:
        reco.append([
            t["medium"],
            (
                "Consigner le p\u00e9rim\u00e8tre de cette note de calcul."
                if lang == "fr"
                else "Record the scope of this calculation note."
            ),
            (
                "Cette \u00e9dition couvre le dimensionnement des conducteurs : courant, ampacit\u00e9, facteurs de correction, chute de tension, marge thermique, neutre/harmoniques et alternatives. Les \u00e9tudes d'appareillage et de coordination font l'objet d'un calcul s\u00e9par\u00e9."
                if lang == "fr"
                else "This edition covers conductor sizing: current, ampacity, correction factors, voltage drop, thermal margin, neutral/harmonics and alternatives. Equipment selection and coordination are addressed separately."
            ),
        ])

    else:
        reco.append([
            t["high"],
            (
                "Compl\u00e9ter la coordination de protection."
                if lang == "fr"
                else "Complete protection coordination."
            ),
            (
                "V\u00e9rifier surcharge, court-circuit minimal/maximal, pouvoir de coupure, s\u00e9lectivit\u00e9, protection des personnes et tenue thermique du c\u00e2ble."
                if lang == "fr"
                else "Check overload, minimum/maximum short-circuit, breaking capacity, selectivity, protection of persons and cable thermal withstand."
            ),
        ])

    story.append(_h110zzi_v1n_table(reco, [19*mm, 58*mm, 98*mm], font_size=6.85))
    story.append(Spacer(1, 5))
    story.append(Paragraph(t["be_note"], styles["V1NSmall"]))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(15*mm, 7*mm, f"{project_name} - {t['title']}")
        canvas.drawRightString(195*mm, 7*mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    pdf = buffer.getvalue()
    buffer.close()
    for lp in logo_paths:
        if lp:
            try:
                _h110zzi_v1n_Path(lp).unlink(missing_ok=True)
            except Exception:
                pass
    return pdf


try:
    router.routes = [
        r for r in router.routes
        if not (getattr(r, "path", "") == "/cable-sizing/pdf" and "POST" in getattr(r, "methods", set()))
    ]
except Exception:
    pass


@router.post("/cable-sizing/pdf")
def h110zzi_v1n_export_detailed_cable_sizing_pdf(payload: dict):
    try:
        metadata, _logos, _result, _form = _h110zzi_v1n_extract(payload)
        pdf_bytes = _h110zzi_v1n_build_pdf(payload)
        filename_base = _h110zzi_v1n_safe_filename(metadata.get("file_name") or metadata.get("project_name") or "rapport_dimensionnement_cable")
        return _H110ZZI_V1N_Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename_base}.pdf"'},
        )
    except Exception as exc:
        raise _H110ZZI_V1N_HTTPException(status_code=500, detail=f"PDF report generation failed: {exc}") from exc
# H1.10ZZI_V1N_PDF_REPORT_NORMATIVE_REFERENCES_SECTION END
