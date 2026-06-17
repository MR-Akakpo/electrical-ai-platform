from __future__ import annotations

from pathlib import Path
from datetime import datetime
import os
import shutil
import subprocess
import sys
import traceback

ROOT = Path(r"C:\Users\user\Documents\electrical-ai-platform")
if not ROOT.exists():
    raise SystemExit(f"PROJECT_ROOT_NOT_FOUND:{ROOT}")

ENGINE = ROOT / "backend/app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py"
PROT_ENGINE = ROOT / "backend/app/engineering/protection_engineering/engine.py"
PROT_INIT = ROOT / "backend/app/engineering/protection_engineering/__init__.py"
FAULT_MODULE = ROOT / "backend/app/engineering/protection_engineering/fault_current.py"
SCHEMA = ROOT / "backend/app/schemas/premium_cable_sizing_schema.py"
FORM = ROOT / "frontend/components/engineering/forms/premium-cable-sizing-form.tsx"
COMP = ROOT / "frontend/components/engineering/cable-sizing/protection-section.tsx"
TEST_FILE = ROOT / "backend/test_automatic_minimum_fault_current.py"
PATCHER = ROOT / "patch_automatic_minimum_fault_current.py"

TARGETS = [ENGINE, PROT_ENGINE, PROT_INIT, SCHEMA, FORM, COMP, FAULT_MODULE, TEST_FILE]
TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
BACKUP = ROOT / "backups" / f"automatic_minimum_fault_current_{TIMESTAMP}"
BACKUP.mkdir(parents=True, exist_ok=True)

PRESENT_BEFORE = {str(path): path.exists() for path in TARGETS}


def backup_path(path: Path) -> None:
    if not path.exists():
        return
    relative = path.relative_to(ROOT)
    destination = BACKUP / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, destination)


def restore() -> None:
    print("ROLLBACK_START", flush=True)
    for path in TARGETS:
        relative = path.relative_to(ROOT)
        saved = BACKUP / relative
        if saved.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(saved, path)
        elif not PRESENT_BEFORE[str(path)] and path.exists():
            path.unlink()
    if PATCHER.exists():
        PATCHER.unlink()
    print("ROLLBACK_COMPLETED_OK", flush=True)


def run(command: list[str], cwd: Path) -> None:
    print("COMMAND:", " ".join(command), flush=True)
    process = subprocess.run(command, cwd=str(cwd), check=False)
    if process.returncode != 0:
        raise RuntimeError(f"COMMAND_FAILED_{process.returncode}: {' '.join(command)}")


for target in TARGETS:
    backup_path(target)

print(f"AUTOMATIC_ICC_MIN_BACKUP_OK:{BACKUP}", flush=True)

PATCH_CODE = 'from pathlib import Path\nimport hashlib, re, sys\n\nROOT = Path(sys.argv[1]).resolve()\nENGINE = ROOT / \'backend/app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py\'\nPROT_ENGINE = ROOT / \'backend/app/engineering/protection_engineering/engine.py\'\nPROT_INIT = ROOT / \'backend/app/engineering/protection_engineering/__init__.py\'\nFAULT_MODULE = ROOT / \'backend/app/engineering/protection_engineering/fault_current.py\'\nSCHEMA = ROOT / \'backend/app/schemas/premium_cable_sizing_schema.py\'\nFORM = ROOT / \'frontend/components/engineering/forms/premium-cable-sizing-form.tsx\'\nCOMP = ROOT / \'frontend/components/engineering/cable-sizing/protection-section.tsx\'\n\nexpected = {\n    ENGINE: \'27c1a2e9973ab9118d71c7e27c29b47562a82a4bd5f2edd3375a83029a477b8f\',\n    PROT_ENGINE: \'502ee8314b7ac3d095fa93c41388da6006912cc303eb5beb87fe96c14a6eb560\',\n    PROT_INIT: \'f8e990f6a4ecb77f7dbbb0b871942abb778ba23d8d74cdca3b9398f8403d7b03\',\n    SCHEMA: \'e9ced132399a2f1e0a02bd8557645b9414cb81d4771aaa963f1f87b7277de304\',\n    FORM: \'880c005525b09982a1b0263619ee4e90f5e7f3691b5cb8bbafc208514260b0be\',\n    COMP: \'32a7198b7c01cea69e0fb74bb22e0937b843178431b62f95046102464dab56b8\',\n}\nfor p,h in expected.items():\n    if not p.exists(): raise SystemExit(f\'MISSING:{p}\')\n    got=hashlib.sha256(p.read_bytes()).hexdigest()\n    if got != h: raise SystemExit(f\'HASH_MISMATCH:{p}:{got}\')\n\nFAULT_MODULE.parent.mkdir(parents=True, exist_ok=True)\nFAULT_MODULE.write_text(r\'\'\'from __future__ import annotations\n\nfrom math import sqrt\nfrom typing import Any\n\n\nSTANDARD_SECTIONS_MM2 = [\n    1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120,\n    150, 185, 240, 300, 400, 500, 630, 800, 1000,\n]\n\n\ndef _norm(value: Any) -> str:\n    return str(value or "").strip().lower().replace("-", "_").replace(" ", "_")\n\n\ndef _positive(value: Any) -> float | None:\n    if value in (None, ""):\n        return None\n    number = float(value)\n    return number if number > 0 else None\n\n\ndef _material_data(material: Any) -> tuple[float, float, str]:\n    key = _norm(material)\n    if key in {"al", "alu", "aluminium", "aluminum"}:\n        return 0.0283, 0.00403, "aluminium"\n    return 0.0175, 0.00393, "copper"\n\n\ndef _conductor_temperature_c(insulation: Any) -> float:\n    key = _norm(insulation)\n    if any(token in key for token in ("xlpe", "epr", "pr", "90")):\n        return 90.0\n    return 70.0\n\n\ndef _protective_conductor_section_mm2(phase_section_mm2: float) -> float:\n    section = float(phase_section_mm2)\n    if section <= 16:\n        return section\n    if section <= 35:\n        return 16.0\n    return section / 2.0\n\n\ndef _source_impedance_ohm(\n    *,\n    current_type: str,\n    system_type: str,\n    voltage_v: float,\n    fault_current_max_ka: float,\n) -> float:\n    current_a = float(fault_current_max_ka) * 1000.0\n    if current_a <= 0:\n        raise ValueError("FAULT_CURRENT_MAX_MUST_BE_POSITIVE")\n\n    if str(current_type).upper() == "DC":\n        return float(voltage_v) / current_a\n\n    if _norm(system_type) == "three_phase":\n        return float(voltage_v) / (sqrt(3.0) * current_a)\n\n    return float(voltage_v) / current_a\n\n\ndef calculate_automatic_minimum_fault_current(\n    *,\n    current_type: str,\n    system_type: str,\n    voltage_v: float,\n    earthing_system: str,\n    source_type: str,\n    fault_current_max_ka: float,\n    cable_length_m: float,\n    phase_section_mm2: float,\n    parallel_count: int,\n    conductor_material: str,\n    insulation_type: str,\n    schneider_icc_aval_ka: float | None = None,\n    calculation_mode: str = "automatic",\n    external_fault_current_min_ka: float | None = None,\n    external_study_reference: str | None = None,\n) -> dict:\n    """Calculate the minimum end-of-circuit fault current.\n\n    The automatic result is conservative: minimum voltage factor, hot-conductor\n    resistance, source impedance derived from the available fault level, and the\n    complete outgoing/return path. Manufacturer-limited sources remain flagged\n    for confirmation instead of being silently treated as stiff networks.\n    """\n\n    mode = _norm(calculation_mode) or "automatic"\n    if mode == "external_study":\n        external_value = _positive(external_fault_current_min_ka)\n        reference = str(external_study_reference or "").strip()\n        if external_value is None or not reference:\n            return {\n                "status": "INSUFFICIENT_DATA",\n                "automatic": False,\n                "fault_current_min_ka": None,\n                "method": "EXTERNAL_STUDY",\n                "missing_data": [\n                    "external_fault_current_min_ka",\n                    "external_study_reference",\n                ],\n                "required_data": [],\n                "warnings": ["La valeur externe exige une référence traçable."],\n                "assumptions": [],\n                "usable_for_magnetic_trip": False,\n            }\n        return {\n            "status": "EXTERNAL_STUDY_VALUE",\n            "automatic": False,\n            "fault_current_min_ka": round(external_value, 4),\n            "method": "EXTERNAL_STUDY",\n            "fault_type": "declared_by_external_study",\n            "external_study_reference": reference,\n            "missing_data": [],\n            "required_data": [],\n            "warnings": ["Valeur imposée par une étude externe, non recalculée par la plateforme."],\n            "assumptions": [],\n            "usable_for_magnetic_trip": True,\n            "confidence": "EXTERNAL_REFERENCE",\n        }\n\n    required = {\n        "voltage_v": _positive(voltage_v),\n        "fault_current_max_ka": _positive(fault_current_max_ka),\n        "cable_length_m": _positive(cable_length_m),\n        "phase_section_mm2": _positive(phase_section_mm2),\n        "parallel_count": _positive(parallel_count),\n    }\n    missing = [name for name, value in required.items() if value is None]\n    if missing:\n        return {\n            "status": "INSUFFICIENT_DATA",\n            "automatic": True,\n            "fault_current_min_ka": None,\n            "method": "AUTOMATIC_END_OF_CIRCUIT",\n            "missing_data": missing,\n            "required_data": [],\n            "warnings": [],\n            "assumptions": [],\n            "usable_for_magnetic_trip": False,\n        }\n\n    voltage = float(required["voltage_v"])\n    icc_max = float(required["fault_current_max_ka"])\n    length = float(required["cable_length_m"])\n    phase_section = float(required["phase_section_mm2"])\n    parallels = int(float(required["parallel_count"]))\n    current = str(current_type or "AC").upper()\n    system = _norm(system_type)\n    earthing = _norm(earthing_system)\n    source = _norm(source_type) or "transformer"\n\n    rho20, alpha, material_name = _material_data(conductor_material)\n    conductor_temperature = _conductor_temperature_c(insulation_type)\n    rho_hot = rho20 * (1.0 + alpha * (conductor_temperature - 20.0))\n    phase_resistance = rho_hot * length / (phase_section * parallels)\n    source_impedance = _source_impedance_ohm(\n        current_type=current,\n        system_type=system,\n        voltage_v=voltage,\n        fault_current_max_ka=icc_max,\n    )\n\n    warnings: list[str] = []\n    required_data: list[str] = []\n    assumptions = [\n        f"Conducteur {material_name} porté à {conductor_temperature:g} °C.",\n        "Impédance de source déduite de l\'Icc maximal disponible au point de départ.",\n        "Connexions, jeux de barres et liaisons intermédiaires non décrits ajoutés uniquement s\'ils sont fournis ailleurs.",\n    ]\n\n    source_limited = source in {\n        "generator", "genset", "groupe", "groupe_electrogene",\n        "ups", "onduleur", "inverter", "convertisseur",\n        "battery", "batterie", "pv", "solar", "photovoltaic",\n    }\n    if source_limited:\n        required_data.append("source_minimum_fault_current_characteristic")\n        warnings.append(\n            "La source peut limiter ou faire décroître le courant de défaut : la caractéristique minimale constructeur reste requise."\n        )\n\n    a50_value = _positive(schneider_icc_aval_ka)\n    a50_applicable = (\n        current == "AC"\n        and system == "three_phase"\n        and 380.0 <= voltage <= 415.0\n        and a50_value is not None\n    )\n\n    if current == "DC":\n        voltage_factor = 0.85\n        return_resistance = phase_resistance\n        loop_impedance = source_impedance + phase_resistance + return_resistance\n        calculated_a = voltage_factor * voltage / loop_impedance\n        fault_type = "positive_negative_loop"\n        method = "DC_SOURCE_AND_HOT_CONDUCTOR_LOOP"\n        assumptions.append("Boucle continue aller-retour calculée avec un facteur de tension minimal de 0,85.")\n    else:\n        voltage_factor = 0.80\n        phase_voltage = voltage / sqrt(3.0) if system == "three_phase" else voltage\n        cable_reactance_per_m = 0.00008\n\n        if earthing in {"tn", "tn_s", "tn_c", "tn_c_s", "tncs", "tns", "tnc"}:\n            pe_section = _protective_conductor_section_mm2(phase_section)\n            pe_resistance = rho_hot * length / (pe_section * parallels)\n            loop_reactance = 2.0 * cable_reactance_per_m * length / parallels\n            loop_impedance = source_impedance + phase_resistance + pe_resistance + loop_reactance\n            calculated_a = voltage_factor * phase_voltage / loop_impedance\n            fault_type = "phase_pe"\n            method = "TN_PHASE_PE_HOT_LOOP"\n            assumptions.append(\n                f"Section PE automatique : {pe_section:g} mm² selon la règle simplifiée liée à la section de phase."\n            )\n            assumptions.append("Facteur de tension minimal 0,80 appliqué à U0.")\n        else:\n            neutral_resistance = phase_resistance\n            loop_reactance = 2.0 * cable_reactance_per_m * length / parallels\n            loop_impedance = source_impedance + phase_resistance + neutral_resistance + loop_reactance\n            calculated_a = voltage_factor * phase_voltage / loop_impedance\n            fault_type = "phase_neutral_reference"\n            method = "AC_PHASE_NEUTRAL_HOT_LOOP"\n            assumptions.append("Boucle phase-neutre de référence calculée avec conducteurs à chaud et facteur de tension 0,80.")\n\n            if earthing in {"tt"}:\n                required_data.extend(["residual_current_device_rating", "earth_electrode_resistance"])\n                warnings.append(\n                    "En TT, la protection contre les contacts indirects doit aussi être vérifiée par le dispositif différentiel et la prise de terre."\n                )\n            elif earthing in {"it"}:\n                required_data.extend(["insulation_monitoring_device", "second_fault_topology"])\n                warnings.append(\n                    "En IT, le premier défaut et le second défaut exigent une étude dédiée de la surveillance d\'isolement et de la boucle concernée."\n                )\n            else:\n                required_data.append("earthing_system")\n                warnings.append(\n                    "Le régime de neutre doit être renseigné pour conclure sur la coupure automatique en défaut d\'isolement."\n                )\n\n    calculated_ka = calculated_a / 1000.0\n    candidate_values = [calculated_ka]\n    if a50_applicable:\n        candidate_values.append(float(a50_value))\n        method = f"{method}+SCHNEIDER_A50_CONSERVATIVE_MINIMUM"\n        assumptions.append("La valeur la plus faible entre la boucle calculée et l\'Icc aval A50 est retenue.")\n\n    resolved_ka = min(candidate_values)\n    if resolved_ka > icc_max:\n        resolved_ka = icc_max\n        warnings.append("La valeur automatique a été plafonnée à l\'Icc maximal du point de départ.")\n\n    confidence = "PRELIMINARY_MANUFACTURER_CONFIRMATION_REQUIRED" if source_limited else "ENGINEERING_CALCULATION"\n    status = "CALCULATED_WITH_REQUIREMENTS" if required_data else "CALCULATED"\n    requirement_labels = {\n        "source_minimum_fault_current_characteristic": "Caractéristique minimale de court-circuit de la source",\n        "residual_current_device_rating": "Sensibilité et temps de coupure du dispositif différentiel",\n        "earth_electrode_resistance": "Résistance de la prise de terre",\n        "insulation_monitoring_device": "Caractéristiques du contrôleur permanent d\'isolement",\n        "second_fault_topology": "Topologie et boucle du second défaut",\n        "earthing_system": "Régime de neutre",\n    }\n    if fault_type == "phase_pe":\n        fault_type_label = "Défaut phase-PE en bout de circuit"\n    elif fault_type == "phase_neutral_reference":\n        fault_type_label = "Court-circuit phase-neutre en bout de circuit"\n    else:\n        fault_type_label = "Boucle positive-négative en bout de circuit"\n\n    if "SCHNEIDER_A50" in method:\n        method_label = "Boucle de défaut à chaud avec contrôle conservatif par l\'Icc aval Schneider A50"\n    elif method == "TN_PHASE_PE_HOT_LOOP":\n        method_label = "Boucle phase-PE à chaud avec tension minimale"\n    elif method == "AC_PHASE_NEUTRAL_HOT_LOOP":\n        method_label = "Boucle phase-neutre à chaud avec tension minimale"\n    else:\n        method_label = "Boucle continue aller-retour à chaud avec tension minimale"\n\n    confidence_label = (\n        "Estimation préliminaire : caractéristique minimale de la source à confirmer"\n        if source_limited\n        else "Calcul d\'ingénierie avec hypothèses conservatrices explicites"\n    )\n\n    return {\n        "status": status,\n        "automatic": True,\n        "fault_current_min_ka": round(resolved_ka, 4),\n        "fault_current_min_a": round(resolved_ka * 1000.0, 1),\n        "fault_current_max_ka": round(icc_max, 4),\n        "method": method,\n        "method_label": method_label,\n        "fault_type": fault_type,\n        "fault_type_label": fault_type_label,\n        "earthing_system": earthing_system,\n        "source_type": source_type,\n        "source_impedance_ohm": round(source_impedance, 6),\n        "loop_impedance_ohm": round(loop_impedance, 6),\n        "phase_section_mm2": phase_section,\n        "protective_conductor_section_mm2": (\n            round(_protective_conductor_section_mm2(phase_section), 3)\n            if current == "AC" and earthing in {"tn", "tn_s", "tn_c", "tn_c_s", "tncs", "tns", "tnc"}\n            else None\n        ),\n        "parallel_count": parallels,\n        "cable_length_m": length,\n        "conductor_temperature_c": conductor_temperature,\n        "voltage_factor": voltage_factor,\n        "schneider_icc_aval_ka": round(float(a50_value), 4) if a50_applicable else None,\n        "missing_data": [],\n        "required_data": list(dict.fromkeys(required_data)),\n        "required_data_labels": [\n            requirement_labels.get(item, item)\n            for item in list(dict.fromkeys(required_data))\n        ],\n        "warnings": warnings,\n        "assumptions": assumptions,\n        "usable_for_magnetic_trip": resolved_ka > 0,\n        "confidence": confidence,\n        "confidence_label": confidence_label,\n    }\n\'\'\', encoding=\'utf-8\')\n\n# __init__.py\ninit = PROT_INIT.read_text(encoding=\'utf-8\')\ninit = init.replace(\n    \'from .engine import analyze_reference_curve, build_protection_engineering_result\\n\',\n    \'from .engine import analyze_reference_curve, build_protection_engineering_result\\nfrom .fault_current import calculate_automatic_minimum_fault_current\\n\'\n)\ninit = init.replace(\n    \'    "build_protection_engineering_result",\\n\',\n    \'    "build_protection_engineering_result",\\n    "calculate_automatic_minimum_fault_current",\\n\'\n)\nPROT_INIT.write_text(init, encoding=\'utf-8\')\n\n# protection engine\ntext = PROT_ENGINE.read_text(encoding=\'utf-8\')\ntext = text.replace(\n\'\'\'    fault_current_max_ka: float,\n    fault_current_min_ka: float | None,\n    design_fault_duration_s: float,\n\'\'\',\n\'\'\'    fault_current_max_ka: float,\n    fault_current_min_ka: float | None,\n    fault_current_calculation: dict | None,\n    design_fault_duration_s: float,\n\'\'\')\ntext = text.replace(\n\'\'\'    icc_max = _positive(fault_current_max_ka)\n    icc_min = _positive(fault_current_min_ka)\n    duration = _positive(design_fault_duration_s)\n\'\'\',\n\'\'\'    icc_max = _positive(fault_current_max_ka)\n    automatic_fault = dict(fault_current_calculation or {})\n    icc_min = _positive(automatic_fault.get("fault_current_min_ka"))\n    if icc_min is None:\n        icc_min = _positive(fault_current_min_ka)\n    duration = _positive(design_fault_duration_s)\n\'\'\')\ntext = text.replace(\n\'\'\'        "fault_currents": {\n            "fault_current_max_ka": icc_max,\n            "fault_current_min_ka": icc_min,\n        },\n\'\'\',\n\'\'\'        "fault_currents": {\n            "fault_current_max_ka": icc_max,\n            "fault_current_min_ka": icc_min,\n        },\n        "fault_current_calculation": automatic_fault,\n\'\'\')\ntext = text.replace(\n\'\'\'    missing_data = list(selection.get("missing_data", []))\n\n    if selection.get("curve") and selection.get("profile_key"):\n\'\'\',\n\'\'\'    missing_data = list(selection.get("missing_data", []))\n    fault_calculation = base.get("fault_current_calculation") or {}\n    engineering_requirements = list(\n        fault_calculation.get("required_data_labels")\n        or fault_calculation.get("required_data", [])\n    )\n\n    if selection.get("curve") and selection.get("profile_key"):\n\'\'\')\ntext = text.replace(\n\'\'\'    elif missing_data:\n        overall = "INSUFFICIENT_DATA"\n    elif selection.get("status") == "MANUFACTURER_DATA_REQUIRED":\n\'\'\',\n\'\'\'    elif missing_data:\n        overall = "INSUFFICIENT_DATA"\n    elif engineering_requirements:\n        overall = "ADDITIONAL_ENGINEERING_DATA_REQUIRED"\n    elif selection.get("status") == "MANUFACTURER_DATA_REQUIRED":\n\'\'\')\ntext = text.replace(\n\'\'\'        "missing_data": missing_data,\n        "selection": selection,\n\'\'\',\n\'\'\'        "missing_data": missing_data,\n        "engineering_requirements": list(dict.fromkeys(engineering_requirements)),\n        "selection": selection,\n\'\'\')\nPROT_ENGINE.write_text(text, encoding=\'utf-8\')\n\n# schema\ntext = SCHEMA.read_text(encoding=\'utf-8\')\ntext = text.replace(\n\'\'\'    # Icc min at the end of the circuit, used only for magnetic-trip proof.\n    fault_current_min_ka: float | None = Field(default=None, gt=0)\n\'\'\',\n\'\'\'    # Automatic by default. External-study override is accepted only with traceability.\n    fault_current_min_mode: str = Field(default="automatic")\n    fault_current_min_ka: float | None = Field(default=None, gt=0)\n    fault_current_min_reference: str | None = Field(default=None)\n\'\'\')\ntext = text.replace(\n\'\'\'        if (\n            self.fault_current_min_ka is not None\n            and self.fault_current_ka is not None\n            and self.fault_current_min_ka > self.fault_current_ka\n        ):\n            raise ValueError("fault_current_min_ka must be <= fault_current_ka")\n\'\'\',\n\'\'\'        minimum_mode = str(self.fault_current_min_mode or "automatic").strip().lower()\n        if minimum_mode not in {"automatic", "external_study"}:\n            raise ValueError("fault_current_min_mode must be automatic or external_study")\n\n        if minimum_mode == "automatic" and self.fault_current_min_ka is not None:\n            raise ValueError("fault_current_min_ka is not accepted in automatic mode")\n\n        if minimum_mode == "external_study":\n            if self.fault_current_min_ka is None or not str(self.fault_current_min_reference or "").strip():\n                raise ValueError("external_study mode requires value and reference")\n            if self.fault_current_min_ka > self.fault_current_ka:\n                raise ValueError("fault_current_min_ka must be <= fault_current_ka")\n\'\'\')\nSCHEMA.write_text(text, encoding=\'utf-8\')\n\n# premium engine imports\ntext = ENGINE.read_text(encoding=\'utf-8\')\ntext = text.replace(\n\'\'\'    analyze_reference_curve,\n    build_protection_engineering_result,\n)\'\'\',\n\'\'\'    analyze_reference_curve,\n    build_protection_engineering_result,\n    calculate_automatic_minimum_fault_current,\n)\'\'\')\n# signature additions\ntext = text.replace(\n\'\'\'    fault_duration_s=1,\n    fault_current_min_ka=None,\n    inrush_current_multiplier=None,\n\'\'\',\n\'\'\'    fault_duration_s=1,\n    fault_current_min_mode="automatic",\n    fault_current_min_ka=None,\n    fault_current_min_reference=None,\n    source_type="transformer",\n    icc_source_mode="auto",\n    inrush_current_multiplier=None,\n\'\'\')\n# A50 candidate domain\ntext = text.replace(\n\'\'\'            if normalize(current_type) != "dc":\n                try:\n                    candidate_schneider_icc = estimate_icc_aval_a50(\'\'\',\n\'\'\'            if (\n                normalize(current_type) != "dc"\n                and normalize(system_type) == "three_phase"\n                and 380 <= float(voltage_v) <= 415\n            ):\n                try:\n                    candidate_schneider_icc = estimate_icc_aval_a50(\'\'\')\n# insert automatic calculation before protection\nold = \'\'\'            protection = select_protection_device(\n                required_current_a=required_current,\n                corrected_ampacity_total_a=corrected_total,\n                fault_current_ka=effective_icc_amont_ka,\n            )\n\n\n            if normalize(current_type) == "dc":\n\'\'\'\nnew = \'\'\'            automatic_fault_current = calculate_automatic_minimum_fault_current(\n                current_type=current_type,\n                system_type=system_type,\n                voltage_v=voltage_v,\n                earthing_system=earthing_system,\n                source_type=source_type,\n                fault_current_max_ka=effective_icc_amont_ka,\n                cable_length_m=cable_length_m,\n                phase_section_mm2=section,\n                parallel_count=parallel_count,\n                conductor_material=conductor_material,\n                insulation_type=insulation_type,\n                schneider_icc_aval_ka=(\n                    candidate_schneider_icc.get("icc_aval_ka")\n                    if candidate_schneider_icc else None\n                ),\n                calculation_mode=fault_current_min_mode,\n                external_fault_current_min_ka=fault_current_min_ka,\n                external_study_reference=fault_current_min_reference,\n            )\n            resolved_fault_current_min_ka = automatic_fault_current.get("fault_current_min_ka")\n\n            protection = select_protection_device(\n                required_current_a=required_current,\n                corrected_ampacity_total_a=corrected_total,\n                fault_current_ka=effective_icc_amont_ka,\n            )\n\n\n            if normalize(current_type) == "dc":\n\'\'\'\nif old not in text: raise SystemExit(\'ENGINE_INSERT_MARKER_NOT_FOUND\')\ntext = text.replace(old,new,1)\n# call result\ntext = text.replace(\n\'\'\'                fault_current_max_ka=effective_icc_amont_ka,\n                fault_current_min_ka=fault_current_min_ka,\n                design_fault_duration_s=fault_duration_s,\n\'\'\',\n\'\'\'                fault_current_max_ka=effective_icc_amont_ka,\n                fault_current_min_ka=resolved_fault_current_min_ka,\n                fault_current_calculation=automatic_fault_current,\n                design_fault_duration_s=fault_duration_s,\n\'\'\')\n# option fields\ntext = text.replace(\n\'\'\'                "candidate_schneider_icc": candidate_schneider_icc,\n                "protection": protection,\n\'\'\',\n\'\'\'                "candidate_schneider_icc": candidate_schneider_icc,\n                "automatic_fault_current": automatic_fault_current,\n                "protection": protection,\n\'\'\')\n# selected final A50 domain\ntext = text.replace(\n\'\'\'    if selected and normalize(current_type) != "dc":\n        try:\n\'\'\',\n\'\'\'    if (\n        selected\n        and normalize(current_type) != "dc"\n        and normalize(system_type) == "three_phase"\n        and 380 <= float(voltage_v) <= 415\n    ):\n        try:\n\'\'\',1)\n# return top level\ntext = text.replace(\n\'\'\'        "protection_engineering": (\n            selected.get("protection", {}).get("protection_engineering")\n            if selected else None\n        ),\n        "short_circuit_schneider_a50": schneider_icc,\n\'\'\',\n\'\'\'        "protection_engineering": (\n            selected.get("protection", {}).get("protection_engineering")\n            if selected else None\n        ),\n        "minimum_fault_current": (\n            selected.get("automatic_fault_current") if selected else None\n        ),\n        "short_circuit_schneider_a50": schneider_icc,\n\'\'\')\n# input summary\ntext = text.replace(\n\'\'\'            "fault_duration_s": fault_duration_s,\n            "fault_current_min_ka": fault_current_min_ka,\n            "inrush_current_multiplier": inrush_current_multiplier,\n\'\'\',\n\'\'\'            "fault_duration_s": fault_duration_s,\n            "fault_current_min_mode": fault_current_min_mode,\n            "fault_current_min_ka": (\n                selected.get("automatic_fault_current", {}).get("fault_current_min_ka")\n                if selected else None\n            ),\n            "fault_current_min_reference": fault_current_min_reference,\n            "source_type": source_type,\n            "inrush_current_multiplier": inrush_current_multiplier,\n\'\'\')\nENGINE.write_text(text, encoding=\'utf-8\')\n\n# form\ntext = FORM.read_text(encoding=\'utf-8\')\ntext = text.replace(\'Les facteurs K seront calculés automatiquement par le backend après lancement du calcul.\', \'Les facteurs K seront calculés automatiquement après lancement du dimensionnement.\')\ntext = text.replace(\'    fault_current_min_ka: null as number | null,\\n\', \'\')\ntext = re.sub(r\'\'\'\\n        fault_current_min_ka:\\n          formData\\.fault_current_min_ka == null\\n            \\? null\\n            : Number\\(formData\\.fault_current_min_ka\\),\'\'\', \'\', text, count=1)\ntext = text.replace(\'      console.log("PAYLOAD_CABLE_SENT", payload)\\n      const backendResults = await runPremiumCableSizing(payload)\\n      console.log("RESULT_CABLE_RECEIVED", backendResults)\\n      setResults(backendResults)\', \'      const calculationResults = await runPremiumCableSizing(payload)\\n      setResults(calculationResults)\')\ntext = text.replace(\'? "Erreur backend durant le dimensionnement rÃƒÆ’Ã‚Â©el"\\n          : "Backend error during real cable sizing"\', \'? "Erreur durant le dimensionnement électrique"\\n          : "Electrical sizing error"\')\ntext = text.replace(\'<Assumption label="Icc min bout de circuit" value={formData.fault_current_min_ka == null ? "A renseigner" : `${formData.fault_current_min_ka} kA`} />\', \'<Assumption label="Icc min bout de circuit" value={results?.minimum_fault_current?.fault_current_min_ka == null ? "Non calculé" : `${results.minimum_fault_current.fault_current_min_ka} kA`} />\')\nFORM.write_text(text, encoding=\'utf-8\')\n\n# component: remove manual field and use automatic result\ntext = COMP.read_text(encoding=\'utf-8\')\ntext = text.replace(\'  const device = engineering?.selected_device ?? protection ?? null\\n\', \'  const device = engineering?.selected_device ?? protection ?? null\\n  const minimumFault = engineering?.fault_current_calculation ?? selectedCable?.automatic_fault_current ?? results?.minimum_fault_current ?? null\\n\')\ntext = text.replace(\'    NON_COMPLIANT: "Non conforme",\\n\', \'    NON_COMPLIANT: "Non conforme",\\n    ADDITIONAL_ENGINEERING_DATA_REQUIRED: "Données complémentaires requises",\\n\')\ntext = text.replace(\'    NON_COMPLIANT: "border-red-200 bg-red-50 text-red-900",\\n\', \'    NON_COMPLIANT: "border-red-200 bg-red-50 text-red-900",\\n    ADDITIONAL_ENGINEERING_DATA_REQUIRED: "border-amber-200 bg-amber-50 text-amber-900",\\n\')\ntext = text.replace(\'\'\'          Le backend sélectionne l&apos;appareil, le calibre, le référentiel et la courbe à partir des données physiques.\n          Aucune courbe ni aucun calibre ne sont choisis manuellement dans ce bloc.\'\'\', \'\'\'          Le moteur de calcul sélectionne l&apos;appareil, le calibre, le référentiel et la courbe à partir des données physiques.\n          L&apos;Icc minimal est déterminé automatiquement pour chaque solution de câble évaluée.\'\'\')\nmanual_block = \'\'\'            <div className="space-y-2">\n              <label className="text-sm font-bold text-slate-700">Icc minimal en bout de circuit</label>\n              <ValidatedNumberInput\n                label="Icc min"\n                unit="kA"\n                value={formData.fault_current_min_ka ?? ""}\n                min={0.001}\n                max={200}\n                step={0.1}\n                field="fault_current_min_ka"\n                formData={formData}\n                setFormData={setFormData}\n                language={language}\n              />\n              <p className="text-xs leading-5 text-slate-500">\n                Utilisé exclusivement pour prouver le déclenchement magnétique garanti.\n              </p>\n            </div>\n\'\'\'\nauto_block = \'\'\'            <div className="space-y-2">\n              <label className="text-sm font-bold text-slate-700">Icc minimal en bout de circuit</label>\n              <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-4">\n                <div className="text-2xl font-black text-emerald-950">\n                  {minimumFault?.fault_current_min_ka == null\n                    ? "Calculé après dimensionnement"\n                    : `${minimumFault.fault_current_min_ka} kA`}\n                </div>\n                <div className="mt-1 text-xs font-bold text-emerald-800">\n                  {minimumFault?.automatic === false ? "Étude externe traçable" : "Calcul automatique"}\n                </div>\n              </div>\n              <p className="text-xs leading-5 text-slate-500">\n                Déterminé à partir de la source, du régime de neutre, de la longueur, de la section, du matériau et de la température du conducteur.\n              </p>\n              {(minimumFault?.method_label || minimumFault?.method) && (\n                <p className="text-xs leading-5 text-slate-600">Méthode : {minimumFault.method_label || minimumFault.method}</p>\n              )}\n            </div>\n\'\'\'\nif manual_block not in text: raise SystemExit(\'COMP_MANUAL_BLOCK_NOT_FOUND\')\ntext = text.replace(manual_block, auto_block, 1)\ntext = text.replace(\'<div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Résultat autoritatif du backend</div>\', \'<div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Résultat de l&apos;étude de protection</div>\')\ntext = text.replace(\'Lance le dimensionnement pour obtenir la protection. Aucune courbe n&apos;est présélectionnée dans le frontend.\', \'Lance le dimensionnement pour obtenir la protection et l&apos;Icc minimal calculé. Aucune courbe n&apos;est présélectionnée.\')\n# show requirements and automatic calculation detail after missing_data\ntext = text.replace(\n\'\'\'                {engineering.missing_data?.length > 0 && (\n                  <div className="mt-2 text-sm">Données manquantes : {engineering.missing_data.join(", ")}</div>\n                )}\n\'\'\',\n\'\'\'                {engineering.missing_data?.length > 0 && (\n                  <div className="mt-2 text-sm">Données manquantes : {engineering.missing_data.join(", ")}</div>\n                )}\n                {engineering.engineering_requirements?.length > 0 && (\n                  <div className="mt-2 text-sm">Vérifications complémentaires : {engineering.engineering_requirements.join(", ")}</div>\n                )}\n\'\'\')\n# Add automatic fault card before 4 grid\nmarker = \'              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">\\n\'\ncard = \'\'\'              <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5">\n                <div className="text-xs font-black uppercase tracking-wide text-emerald-800">Icc minimal calculé automatiquement</div>\n                <div className="mt-2 text-2xl font-black text-emerald-950">\n                  {minimumFault?.fault_current_min_ka == null ? "Non disponible" : `${minimumFault.fault_current_min_ka} kA`}\n                </div>\n                <div className="mt-2 text-sm leading-6 text-emerald-900">\n                  Type de défaut : {minimumFault?.fault_type_label || minimumFault?.fault_type || "à déterminer"}<br />\n                  Méthode : {minimumFault?.method_label || minimumFault?.method || "à déterminer"}<br />\n                  Confiance : {minimumFault?.confidence_label || minimumFault?.confidence || "à déterminer"}\n                </div>\n                {minimumFault?.warnings?.length > 0 && (\n                  <div className="mt-3 text-xs leading-5 text-amber-800">\n                    {minimumFault.warnings.map((warning: string, index: number) => (\n                      <div key={`${index}-${warning}`}>• {warning}</div>\n                    ))}\n                  </div>\n                )}\n              </div>\n\n\'\'\'\nif marker not in text: raise SystemExit(\'COMP_GRID_MARKER_NOT_FOUND\')\ntext = text.replace(marker, card + marker, 1)\nCOMP.write_text(text, encoding=\'utf-8\')\n\n# Static sanity\nfor p in [FORM, COMP]:\n    s=p.read_text(encoding=\'utf-8\').lower()\n    for phrase in [\'backend\', \'frontend\']:\n        if phrase in s:\n            raise SystemExit(f\'VISIBLE_ARCH_TERM_REMAINS:{p}:{phrase}\')\n\nprint(\'PATCH_OK\')\n'

try:
    PATCHER.write_text(PATCH_CODE, encoding="utf-8")

    print("PATCH_AUTOMATIC_ICC_MIN_START", flush=True)
    run([sys.executable, "-u", "-X", "utf8", str(PATCHER), str(ROOT)], ROOT)
    print("PATCH_AUTOMATIC_ICC_MIN_OK", flush=True)

    print("PYTHON_COMPILE_START", flush=True)
    run([
        sys.executable, "-m", "py_compile",
        str(FAULT_MODULE),
        str(PROT_ENGINE),
        str(PROT_INIT),
        str(ENGINE),
        str(SCHEMA),
    ], ROOT / "backend")
    print("PYTHON_COMPILE_OK", flush=True)

    TEST_FILE.write_text(r'''from app.engineering.protection_engineering.fault_current import (
    calculate_automatic_minimum_fault_current,
)


def calculate(**overrides):
    data = {
        "current_type": "AC",
        "system_type": "three_phase",
        "voltage_v": 400,
        "earthing_system": "TN-S",
        "source_type": "transformer",
        "fault_current_max_ka": 36,
        "cable_length_m": 120,
        "phase_section_mm2": 25,
        "parallel_count": 1,
        "conductor_material": "copper",
        "insulation_type": "XLPE",
        "schneider_icc_aval_ka": 1.2,
    }
    data.update(overrides)
    return calculate_automatic_minimum_fault_current(**data)


tn = calculate()
assert tn["automatic"] is True
assert tn["fault_type"] == "phase_pe"
assert 0 < tn["fault_current_min_ka"] < 36
assert tn["usable_for_magnetic_trip"] is True

longer = calculate(cable_length_m=240)
assert longer["fault_current_min_ka"] < tn["fault_current_min_ka"]

larger = calculate(phase_section_mm2=50)
assert larger["fault_current_min_ka"] > tn["fault_current_min_ka"]

tt = calculate(earthing_system="TT")
assert "residual_current_device_rating" in tt["required_data"]
assert "earth_electrode_resistance" in tt["required_data"]

it = calculate(earthing_system="IT")
assert "insulation_monitoring_device" in it["required_data"]
assert "second_fault_topology" in it["required_data"]

limited = calculate(source_type="UPS")
assert "source_minimum_fault_current_characteristic" in limited["required_data"]
assert limited["status"] == "CALCULATED_WITH_REQUIREMENTS"

dc = calculate_automatic_minimum_fault_current(
    current_type="DC",
    system_type="dc",
    voltage_v=48,
    earthing_system="isolated",
    source_type="battery",
    fault_current_max_ka=5,
    cable_length_m=20,
    phase_section_mm2=16,
    parallel_count=1,
    conductor_material="copper",
    insulation_type="XLPE",
)
assert 0 < dc["fault_current_min_ka"] < 5
assert dc["fault_type"] == "positive_negative_loop"

external = calculate_automatic_minimum_fault_current(
    current_type="AC",
    system_type="three_phase",
    voltage_v=400,
    earthing_system="TN-S",
    source_type="transformer",
    fault_current_max_ka=36,
    cable_length_m=120,
    phase_section_mm2=25,
    parallel_count=1,
    conductor_material="copper",
    insulation_type="XLPE",
    calculation_mode="external_study",
    external_fault_current_min_ka=0.7,
    external_study_reference="ETUDE-CC-001",
)
assert external["automatic"] is False
assert external["fault_current_min_ka"] == 0.7

print("ALL_AUTOMATIC_MINIMUM_FAULT_CURRENT_TESTS_PASS")
''', encoding="utf-8")

    print("AUTOMATIC_ICC_MIN_TESTS_START", flush=True)
    run([sys.executable, "-u", "-X", "utf8", str(TEST_FILE)], ROOT / "backend")
    print("AUTOMATIC_ICC_MIN_TESTS_OK", flush=True)

    optional_tests = [
        "test_protection_engineering_automatic.py",
        "test_tripping_curve_engineering.py",
        "test_engine_schneider_reference_examples.py",
    ]
    for test_name in optional_tests:
        test_path = ROOT / "backend" / test_name
        if test_path.exists():
            print(f"REGRESSION_TEST_START:{test_name}", flush=True)
            run([sys.executable, "-u", "-X", "utf8", str(test_path)], ROOT / "backend")
            print(f"REGRESSION_TEST_OK:{test_name}", flush=True)

    form_text = FORM.read_text(encoding="utf-8").lower()
    component_text = COMP.read_text(encoding="utf-8").lower()
    combined_ui = form_text + "\n" + component_text

    if "field=\"fault_current_min_ka\"" in component_text:
        raise RuntimeError("MANUAL_ICC_MIN_INPUT_REMAINS")
    if "formdata.fault_current_min_ka" in form_text:
        raise RuntimeError("MANUAL_ICC_MIN_PAYLOAD_REMAINS")
    if "backend" in combined_ui or "frontend" in combined_ui:
        raise RuntimeError("TECHNICAL_ARCHITECTURE_TERM_REMAINS_IN_ENGINEER_VIEW")
    if "calculate_automatic_minimum_fault_current" not in ENGINE.read_text(encoding="utf-8"):
        raise RuntimeError("AUTOMATIC_ICC_MIN_NOT_CONNECTED")
    if '"minimum_fault_current"' not in ENGINE.read_text(encoding="utf-8"):
        raise RuntimeError("AUTOMATIC_ICC_MIN_NOT_EXPOSED")

    print("STATIC_ENGINEERING_VALIDATION_OK", flush=True)
    print("ENGINEER_VIEW_TERMS_SANITIZED_OK", flush=True)

    if os.environ.get("SKIP_FRONTEND_BUILD") != "1":
        npm = shutil.which("npm.cmd") or shutil.which("npm")
        if not npm:
            raise RuntimeError("NPM_NOT_FOUND")
        print("FRONTEND_BUILD_START", flush=True)
        run([npm, "run", "build"], ROOT / "frontend")
        print("FRONTEND_BUILD_OK", flush=True)

    if PATCHER.exists():
        PATCHER.unlink()

    print("AUTOMATIC_MINIMUM_FAULT_CURRENT_ALL_CHECKS_OK", flush=True)
    print(f"BACKUP_PATH={BACKUP}", flush=True)
    print("NO_GIT_COMMIT_PERFORMED", flush=True)

except Exception as exc:
    print(f"AUTOMATIC_MINIMUM_FAULT_CURRENT_FAILED:{exc}", flush=True)
    traceback.print_exc()
    restore()
    raise
