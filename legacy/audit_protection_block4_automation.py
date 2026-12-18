from __future__ import annotations

from pathlib import Path
from datetime import datetime
import ast
import json
import re
import sys

ROOT = Path.cwd()
FRONTEND = ROOT / "frontend"
BACKEND = ROOT / "backend"

if not FRONTEND.is_dir() or not BACKEND.is_dir():
    raise SystemExit(
        "PROJECT_ROOT_NOT_FOUND: exÃ©cuter depuis la racine contenant frontend/ et backend/"
    )

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
OUT = ROOT / "reports" / f"protection_block4_automation_audit_{STAMP}"
OUT.mkdir(parents=True, exist_ok=True)

MANUAL_SELECTION_KEYS = [
    "breaker_curve",
    "breaker_curve_profile",
    "protection_type",
    "protection_type_request",
    "protection_rated_current_a",
]

DERIVATION_INPUTS = [
    "current_type",
    "system_type",
    "load_type",
    "load_behavior",
    "inrush_current_multiple",
    "inrush_duration_ms",
    "motor_starting_method",
    "external_overload_protection",
    "fault_current_ka",
    "fault_current_min_ka",
    "fault_current_max_ka",
    "design_current_a",
    "corrected_ampacity_total_a",
]

EXPECTED_BACKEND_OUTPUTS = [
    "selected_curve",
    "selected_profile",
    "selection_reason",
    "rated_current_a",
    "protection_type",
    "breaking_capacity_ka",
    "magnetic_threshold_min_a",
    "magnetic_threshold_max_a",
    "magnetic_guaranteed",
    "fault_current_multiple_in",
    "overall_status",
]

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")

def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except Exception:
        return str(path)

def files(patterns: list[str]) -> list[Path]:
    out: list[Path] = []
    for pattern in patterns:
        for p in ROOT.glob(pattern):
            if p.is_file() and p not in out:
                out.append(p)
    return out

def files_containing(patterns: list[str], tokens: list[str]) -> list[Path]:
    return [
        p for p in files(patterns)
        if any(token in read(p) for token in tokens)
    ]

def hits(path: Path, patterns: list[str]) -> list[dict]:
    rows = []
    for no, line in enumerate(read(path).splitlines(), 1):
        if any(re.search(pattern, line, re.I) for pattern in patterns):
            rows.append({"line": no, "text": line.rstrip()})
    return rows

def function_names(path: Path) -> list[str]:
    try:
        tree = ast.parse(read(path))
    except Exception:
        return []
    return [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

report = {
    "project_root": str(ROOT),
    "generated_at": STAMP,
    "principle": (
        "Aucune courbe, norme, famille ou protection ne doit Ãªtre choisie "
        "arbitrairement dans le Bloc 4. Les rÃ©sultats doivent Ãªtre dÃ©rivÃ©s "
        "de paramÃ¨tres techniques et calculÃ©s par le backend."
    ),
    "files": {},
    "findings": [],
    "checks": {},
    "required_final_contract": {
        "source_inputs": [
            "type de courant AC/DC",
            "type de charge",
            "courant d'appel et durÃ©e",
            "mode de dÃ©marrage moteur",
            "prÃ©sence d'une protection thermique externe",
            "Ib et Iz issus des blocs prÃ©cÃ©dents",
            "Icc max et Icc min calculÃ©s",
            "contraintes normatives et catalogue produit",
        ],
        "derived_outputs": [
            "type de protection",
            "famille produit",
            "norme applicable",
            "courbe sÃ©lectionnÃ©e",
            "calibre In",
            "pouvoir de coupure",
            "seuils magnÃ©tiques",
            "temps et diagnostic",
            "statut de conformitÃ©",
            "justification de sÃ©lection",
        ],
    },
}

def finding(code: str, severity: str, message: str, evidence=None):
    report["findings"].append({
        "code": code,
        "severity": severity,
        "message": message,
        "evidence": evidence,
    })

protection_components = files_containing(
    [
        "frontend/components/engineering/cable-sizing/*.tsx",
        "frontend/src/components/engineering/cable-sizing/*.tsx",
    ],
    [
        "Coordination des protections",
        "PROTECTION ENGINEERING",
        "CURVE_PROFILES",
        "TRIPPING_CURVE_PROFILES",
    ],
)

forms = files_containing(
    [
        "frontend/components/engineering/forms/*.tsx",
        "frontend/src/components/engineering/forms/*.tsx",
    ],
    ["runPremiumCableSizing", "fault_duration_s"],
)

engines = files_containing(
    [
        "backend/app/engineering/**/*.py",
        "backend/app/services/**/*.py",
    ],
    ["run_premium_cable_sizing", "analyze_tripping_curve"],
)

schemas = files_containing(
    ["backend/app/schemas/*.py"],
    ["fault_duration_s", "breaker_curve"],
)

routes = files_containing(
    ["backend/app/**/*.py"],
    ["run_premium_cable_sizing"],
)

report["files"] = {
    "protection_components": [rel(p) for p in protection_components],
    "forms": [rel(p) for p in forms],
    "engines": [rel(p) for p in engines],
    "schemas": [rel(p) for p in schemas],
    "routes": [rel(p) for p in routes],
}

# ------------------------------------------------------------
# 1. Frontend: les courbes sont-elles exposÃ©es comme choix ?
# ------------------------------------------------------------
for p in protection_components:
    text = read(p)

    select_patterns = [
        r'onChange=.*breaker_curve',
        r'updateField\("breaker_curve"',
        r'breaker_curve:\s*key',
        r'breaker_curve_profile:\s*groupKey',
        r'<option[^>]+value=.*iec',
    ]
    selection_hits = hits(p, select_patterns)
    report["checks"][f"{rel(p)}::manual_curve_selection"] = selection_hits

    if selection_hits:
        finding(
            "CURVES_EXPOSED_AS_MANUAL_SELECTION",
            "CRITICAL",
            (
                "Le Bloc 4 permet encore Ã  l'utilisateur de choisir directement "
                "la courbe ou le profil. Le modÃ¨le final doit seulement afficher "
                "la courbe dÃ©terminÃ©e par le moteur."
            ),
            {"file": rel(p), "lines": selection_hits},
        )

    if "useMemo" in text and (
        "magnetic" in text.lower()
        or "fault_current_multiple" in text.lower()
        or "Icc / In" in text
    ):
        finding(
            "FRONTEND_DUPLICATES_ENGINEERING_DECISION",
            "HIGH",
            (
                "Le frontend recalcule localement une dÃ©cision technique. "
                "Le backend doit Ãªtre la seule source de vÃ©ritÃ©."
            ),
            rel(p),
        )

    if "openedCurve" in text:
        report["checks"][f"{rel(p)}::curve_modal"] = True
    else:
        finding(
            "NO_SELECTED_CURVE_MODAL",
            "MEDIUM",
            "Aucun affichage technique de la courbe retenue n'a Ã©tÃ© dÃ©tectÃ©.",
            rel(p),
        )

# ------------------------------------------------------------
# 2. Formulaire/payload: les rÃ©sultats dÃ©rivÃ©s sont-ils envoyÃ©s comme inputs ?
# ------------------------------------------------------------
for p in forms:
    text = read(p)
    manual_payload = {}
    for key in MANUAL_SELECTION_KEYS:
        line_list = hits(p, [rf"\b{re.escape(key)}\s*:"])
        if line_list:
            manual_payload[key] = line_list

    report["checks"][f"{rel(p)}::manual_payload_fields"] = manual_payload

    if any(k in manual_payload for k in ["breaker_curve", "breaker_curve_profile"]):
        finding(
            "DERIVED_CURVE_SENT_AS_INPUT",
            "CRITICAL",
            (
                "La courbe et/ou le profil sont envoyÃ©s au backend comme choix du formulaire. "
                "Ils doivent Ãªtre calculÃ©s par le backend Ã  partir des paramÃ¨tres techniques."
            ),
            {"file": rel(p), "fields": manual_payload},
        )

    if "protection_rated_current_a" in manual_payload:
        finding(
            "RATED_CURRENT_EXPOSED_AS_PRIMARY_INPUT",
            "HIGH",
            (
                "Le calibre In est envoyÃ© comme entrÃ©e de premier niveau. "
                "Dans le mode automatique, il doit Ãªtre issu de Ib, Iz et des calibres normalisÃ©s."
            ),
            rel(p),
        )

    dependency_presence = {
        key: bool(re.search(rf"\b{re.escape(key)}\b", text))
        for key in DERIVATION_INPUTS
    }
    report["checks"][f"{rel(p)}::derivation_input_presence"] = dependency_presence

# ------------------------------------------------------------
# 3. Backend: existe-t-il un vrai sÃ©lecteur dÃ©terministe ?
# ------------------------------------------------------------
for p in engines:
    text = read(p)
    fn = function_names(p)
    report["checks"][f"{rel(p)}::functions"] = fn

    deterministic_markers = [
        "select_protection_device",
        "analyze_tripping_curve",
        "TRIPPING_CURVE_PROFILES",
    ]
    present = {m: m in text for m in deterministic_markers}
    report["checks"][f"{rel(p)}::deterministic_markers"] = present

    if not all(present.values()):
        finding(
            "INCOMPLETE_BACKEND_AUTOMATION_CHAIN",
            "BLOCKER",
            (
                "La chaÃ®ne backend ne contient pas tous les Ã©lÃ©ments attendus : "
                "sÃ©lection appareil, sÃ©lection/analyse courbe et profils normatifs."
            ),
            {"file": rel(p), "markers": present},
        )

    silent_fallbacks = hits(
        p,
        [
            r'if profile is None',
            r'curve_key = next\(iter',
            r'or "C"',
            r'else "iec60898_ac"',
            r'fallback',
        ],
    )
    report["checks"][f"{rel(p)}::silent_fallbacks"] = silent_fallbacks

    if silent_fallbacks:
        finding(
            "SILENT_DEFAULT_OR_FALLBACK",
            "CRITICAL",
            (
                "Le moteur contient des valeurs par dÃ©faut ou replis silencieux. "
                "En ingÃ©nierie, une donnÃ©e insuffisante doit produire INSUFFICIENT_DATA, "
                "pas une courbe C ou un profil par dÃ©faut."
            ),
            {"file": rel(p), "lines": silent_fallbacks},
        )

    engine_dependencies = {
        key: bool(re.search(rf"\b{re.escape(key)}\b", text))
        for key in DERIVATION_INPUTS
    }
    report["checks"][f"{rel(p)}::engine_dependencies"] = engine_dependencies

    essential = [
        "current_type",
        "load_type",
        "fault_current_ka",
        "design_current_a",
        "corrected_ampacity_total_a",
    ]
    missing = [key for key in essential if not engine_dependencies.get(key)]
    if missing:
        finding(
            "AUTO_SELECTION_DEPENDENCIES_MISSING",
            "BLOCKER",
            "Le moteur ne dÃ©pend pas encore de toutes les donnÃ©es nÃ©cessaires Ã  une sÃ©lection automatique.",
            {"file": rel(p), "missing": missing},
        )

    if "fault_current_min_ka" not in text and "icc_min" not in text.lower():
        finding(
            "NO_MINIMUM_FAULT_CURRENT_FOR_TRIP",
            "CRITICAL",
            (
                "Aucun Icc minimal distinct n'est dÃ©tectÃ©. "
                "Le dÃ©clenchement garanti doit Ãªtre contrÃ´lÃ© avec Icc min en bout de circuit."
            ),
            rel(p),
        )

    product_specific = any(
        token in text
        for token in [
            "iC60",
            "NG125",
            "C120",
            "C60",
            "product_family",
            "device_family",
            "catalog",
        ]
    )
    report["checks"][f"{rel(p)}::product_specific_profiles"] = product_specific
    if not product_specific:
        finding(
            "GENERIC_PROFILE_NOT_PRODUCT_SPECIFIC",
            "CRITICAL",
            (
                "Les seuils et tempÃ©ratures sont traitÃ©s comme profils gÃ©nÃ©riques. "
                "Le document constructeur montre des diffÃ©rences selon la famille produit; "
                "la courbe affichÃ©e doit correspondre au produit rÃ©ellement sÃ©lectionnÃ©."
            ),
            rel(p),
        )

# ------------------------------------------------------------
# 4. SchÃ©ma: validation stricte et interdiction des combinaisons impossibles
# ------------------------------------------------------------
for p in schemas:
    text = read(p)

    if "model_validator" not in text and "field_validator" not in text:
        finding(
            "NO_STRICT_SCHEMA_VALIDATION",
            "HIGH",
            (
                "Le schÃ©ma ne semble pas valider les dÃ©pendances AC/DC, produit, courbe MA "
                "et protection thermique externe."
            ),
            rel(p),
        )

    if re.search(r'breaker_curve\s*:\s*str\s*=\s*Field\(default="C"', text):
        finding(
            "SCHEMA_DEFAULT_CURVE_C",
            "CRITICAL",
            (
                "Le schÃ©ma impose C par dÃ©faut. "
                "Le moteur doit sÃ©lectionner la courbe ou refuser le calcul faute de donnÃ©es."
            ),
            rel(p),
        )

# ------------------------------------------------------------
# 5. Route: les rÃ©sultats backend sont-ils renvoyÃ©s ?
# ------------------------------------------------------------
for p in routes:
    report["checks"][f"{rel(p)}::route_lines"] = hits(
        p,
        [
            r"run_premium_cable_sizing",
            r"model_dump",
            r"curve_analysis",
            r"protection_engineering",
            r"return",
        ],
    )

# ------------------------------------------------------------
# 6. DonnÃ©es de rÃ©fÃ©rence constructeur
# ------------------------------------------------------------
catalog_candidates = files([
    "backend/**/*.json",
    "backend/**/*.yaml",
    "backend/**/*.yml",
    "backend/**/*.csv",
])
catalog_candidates = [
    p for p in catalog_candidates
    if any(token in read(p) for token in ["iC60", "NG125", "C120", "C60", "CA908024E"])
]
report["files"]["catalog_candidates"] = [rel(p) for p in catalog_candidates]

if not catalog_candidates:
    finding(
        "NO_STRUCTURED_MANUFACTURER_CATALOG",
        "CRITICAL",
        (
            "Aucune base structurÃ©e produit/courbe/tempÃ©rature/pouvoir de coupure n'a Ã©tÃ© dÃ©tectÃ©e. "
            "Les images seules ne suffisent pas pour une sÃ©lection automatique fiable."
        ),
    )

# ------------------------------------------------------------
# 7. Verdict
# ------------------------------------------------------------
order = {"BLOCKER": 0, "CRITICAL": 1, "HIGH": 2, "MEDIUM": 3, "LOW": 4}
report["findings"].sort(key=lambda x: order.get(x["severity"], 99))

blockers = [x for x in report["findings"] if x["severity"] == "BLOCKER"]
criticals = [x for x in report["findings"] if x["severity"] == "CRITICAL"]

if blockers:
    verdict = "BLOCKED_BEFORE_AUTOMATIC_ENGINE_PATCH"
elif criticals:
    verdict = "AUTOMATION_REDESIGN_REQUIRED"
else:
    verdict = "READY_FOR_AUTOMATIC_ENGINE_PATCH"

report["verdict"] = verdict

json_path = OUT / "protection_block4_automation_audit.json"
txt_path = OUT / "protection_block4_automation_audit.txt"

json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

lines = [
    "AUDIT AUTOMATISATION BLOC 4 - PROTECTION ENGINEERING",
    "=" * 76,
    f"Projet  : {ROOT}",
    f"Verdict : {verdict}",
    "",
    "PRINCIPE",
    report["principle"],
    "",
    "CONSTATS",
]

if not report["findings"]:
    lines.append("- Aucun Ã©cart dÃ©tectÃ© automatiquement.")
else:
    for item in report["findings"]:
        lines.append(f"- [{item['severity']}] {item['code']}")
        lines.append(f"  {item['message']}")
        if item["evidence"]:
            lines.append(f"  Preuve: {item['evidence']}")

lines += [
    "",
    "CONTRAT FINAL ATTENDU",
    "- Les paramÃ¨tres physiques/projet sont des entrÃ©es.",
    "- La norme, le produit, le calibre, la courbe et le statut sont des sorties backend.",
    "- La plateforme n'affiche que la courbe effectivement retenue.",
    "- Aucune valeur par dÃ©faut silencieuse n'est admise.",
    "- Si les donnÃ©es sont insuffisantes: INSUFFICIENT_DATA.",
    "",
    f"Rapport TXT  : {txt_path}",
    f"Rapport JSON : {json_path}",
]

txt_path.write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))

