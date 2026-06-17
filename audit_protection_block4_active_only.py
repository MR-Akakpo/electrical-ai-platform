from __future__ import annotations

from pathlib import Path
from datetime import datetime
import json
import re


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path.cwd()

ENGINE = (
    ROOT
    / "backend"
    / "app"
    / "engineering"
    / "cable_sizing_premium"
    / "cable_sizing_premium_engine.py"
)

SCHEMA = (
    ROOT
    / "backend"
    / "app"
    / "schemas"
    / "premium_cable_sizing_schema.py"
)

FORM = (
    ROOT
    / "frontend"
    / "components"
    / "engineering"
    / "forms"
    / "premium-cable-sizing-form.tsx"
)

PROTECTION = (
    ROOT
    / "frontend"
    / "components"
    / "engineering"
    / "cable-sizing"
    / "protection-section.tsx"
)

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

REPORT_DIR = (
    ROOT
    / "reports"
    / f"protection_block4_active_only_{STAMP}"
)

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

FILES = {
    "engine": ENGINE,
    "schema": SCHEMA,
    "form": FORM,
    "protection": PROTECTION,
}


# ============================================================
# OUTILS
# ============================================================

def read(path: Path) -> str:
    return path.read_text(
        encoding="utf-8",
        errors="ignore",
    )


def line_hits(
    path: Path,
    patterns: list[str],
) -> list[dict]:

    result: list[dict] = []

    for number, line in enumerate(
        read(path).splitlines(),
        start=1,
    ):

        if any(
            re.search(
                pattern,
                line,
                flags=re.I,
            )
            for pattern in patterns
        ):

            result.append(
                {
                    "line": number,
                    "text": line.rstrip(),
                }
            )

    return result


def add_finding(
    findings: list[dict],
    code: str,
    severity: str,
    message: str,
    evidence=None,
) -> None:

    findings.append(
        {
            "code": code,
            "severity": severity,
            "message": message,
            "evidence": evidence,
        }
    )


# ============================================================
# VÉRIFICATION DES FICHIERS ACTIFS
# ============================================================

for name, path in FILES.items():

    if not path.exists():

        raise SystemExit(
            f"ACTIVE_FILE_NOT_FOUND: {name} -> {path}"
        )


# ============================================================
# LECTURE DES FICHIERS
# ============================================================

engine = read(ENGINE)
schema = read(SCHEMA)
form = read(FORM)
protection = read(PROTECTION)

findings: list[dict] = []


# ============================================================
# 1. CHAÎNE BACKEND
# ============================================================

backend_markers = {
    "select_protection_device":
        "select_protection_device" in engine,

    "analyze_tripping_curve":
        "analyze_tripping_curve" in engine,

    "TRIPPING_CURVE_PROFILES":
        "TRIPPING_CURVE_PROFILES" in engine,
}

if not all(backend_markers.values()):

    add_finding(
        findings,
        "ACTIVE_BACKEND_CHAIN_INCOMPLETE",
        "BLOCKER",
        (
            "Le moteur actif ne contient pas toute la chaîne "
            "de sélection de protection et d'analyse des courbes."
        ),
        backend_markers,
    )


# ============================================================
# 2. COURBES ENCORE SÉLECTIONNABLES MANUELLEMENT
# ============================================================

manual_curve_lines = line_hits(
    PROTECTION,
    [
        r'updateField\("breaker_curve"',
        r'breaker_curve:\s*key',
        r'breaker_curve_profile:\s*groupKey',
        r'onChange=.*breaker_curve',
        r'<option[^>]+value=.*iec',
    ],
)

if manual_curve_lines:

    add_finding(
        findings,
        "MANUAL_CURVE_SELECTION_ACTIVE",
        "CRITICAL",
        (
            "Le Bloc 4 actif permet encore le choix manuel "
            "de la courbe ou du profil normatif."
        ),
        manual_curve_lines,
    )


# ============================================================
# 3. PARAMÈTRES DÉRIVÉS ENVOYÉS COMME ENTRÉES
# ============================================================

derived_input_keys = [
    "breaker_curve",
    "breaker_curve_profile",
    "protection_type_request",
    "protection_rated_current_a",
]

payload_hits: dict[str, list[dict]] = {}

for key in derived_input_keys:

    rows = line_hits(
        FORM,
        [
            rf"\b{re.escape(key)}\s*:",
        ],
    )

    if rows:

        payload_hits[key] = rows


if (
    "breaker_curve" in payload_hits
    or "breaker_curve_profile" in payload_hits
):

    add_finding(
        findings,
        "DERIVED_CURVE_SENT_TO_BACKEND",
        "CRITICAL",
        (
            "La courbe ou le profil sont encore envoyés "
            "au backend comme choix du formulaire."
        ),
        payload_hits,
    )


# ============================================================
# 4. DOUBLON DU CALIBRE DANS LE PAYLOAD
# ============================================================

payload_rated_lines = line_hits(
    FORM,
    [
        (
            r"protection_rated_current_a\s*:\s*"
            r"Number\(formData\.protection_rated_current_a"
        ),
    ],
)

if len(payload_rated_lines) > 1:

    add_finding(
        findings,
        "DUPLICATE_RATED_CURRENT_PAYLOAD",
        "CRITICAL",
        (
            "Le payload contient plusieurs affectations "
            "de protection_rated_current_a."
        ),
        payload_rated_lines,
    )


# ============================================================
# 5. VALEURS PAR DÉFAUT SILENCIEUSES
# ============================================================

silent_defaults = line_hits(
    ENGINE,
    [
        r'if profile is None',
        r'else "iec60898_ac"',
        r'breaker_curve or "C"',
        r'curve_key = next\(iter',
    ],
)

if silent_defaults:

    add_finding(
        findings,
        "ACTIVE_SILENT_ENGINEERING_DEFAULTS",
        "CRITICAL",
        (
            "Le moteur actif choisit encore silencieusement "
            "un profil ou une courbe par défaut."
        ),
        silent_defaults,
    )


# ============================================================
# 6. COURBE C PAR DÉFAUT DANS LE SCHÉMA
# ============================================================

schema_default_curve = line_hits(
    SCHEMA,
    [
        (
            r'breaker_curve\s*:\s*str\s*='
            r'\s*Field\(default="C"'
        ),
    ],
)

if schema_default_curve:

    add_finding(
        findings,
        "ACTIVE_SCHEMA_DEFAULT_CURVE_C",
        "CRITICAL",
        (
            "Le schéma actif impose encore la courbe C "
            "comme valeur par défaut."
        ),
        schema_default_curve,
    )


# ============================================================
# 7. ICC MINIMUM ET ICC MAXIMUM
# ============================================================

has_icc_min = bool(
    re.search(
        r"\bfault_current_min_ka\b|\bicc_min\b",
        engine,
        flags=re.I,
    )
)

has_icc_max = bool(
    re.search(
        r"\bfault_current_max_ka\b|\bicc_max\b",
        engine,
        flags=re.I,
    )
)

if not has_icc_min:

    add_finding(
        findings,
        "ACTIVE_NO_ICC_MIN",
        "CRITICAL",
        (
            "Le moteur actif ne distingue pas clairement "
            "l'Icc minimum utilisé pour vérifier "
            "le déclenchement magnétique garanti."
        ),
    )

if not has_icc_max:

    add_finding(
        findings,
        "ACTIVE_NO_EXPLICIT_ICC_MAX",
        "HIGH",
        (
            "Le moteur actif ne distingue pas explicitement "
            "l'Icc maximum utilisé pour le pouvoir de coupure."
        ),
    )


# ============================================================
# 8. CATALOGUE CONSTRUCTEUR STRUCTURÉ
# ============================================================

catalog_root = (
    ROOT
    / "backend"
    / "app"
    / "engineering"
    / "protection_catalog"
)

catalog_files: list[Path] = []

if catalog_root.exists():

    catalog_files = [
        path
        for path in catalog_root.rglob("*")
        if (
            path.is_file()
            and path.suffix.lower()
            in {
                ".json",
                ".yaml",
                ".yml",
                ".csv",
                ".py",
            }
        )
    ]

if not catalog_files:

    add_finding(
        findings,
        "ACTIVE_NO_STRUCTURED_MANUFACTURER_CATALOG",
        "CRITICAL",
        (
            "Aucun catalogue constructeur structuré "
            "n'est présent pour sélectionner le produit, "
            "la norme et la courbe."
        ),
    )


# ============================================================
# 9. DUPLICATION DE LOGIQUE DANS LE FRONTEND
# ============================================================

frontend_local_logic = (
    "useMemo" in protection
    and (
        "magnetic" in protection.lower()
        or "fault_current_multiple" in protection.lower()
        or "Icc / In" in protection
    )
)

if frontend_local_logic:

    add_finding(
        findings,
        "ACTIVE_FRONTEND_DUPLICATES_BACKEND",
        "HIGH",
        (
            "Le Bloc 4 actif recalcule encore localement "
            "le diagnostic au lieu d'afficher uniquement "
            "le résultat du backend."
        ),
    )


# ============================================================
# 10. VALIDATION CROISÉE DU SCHÉMA
# ============================================================

has_validator = (
    "model_validator" in schema
    or "field_validator" in schema
)

if not has_validator:

    add_finding(
        findings,
        "ACTIVE_SCHEMA_NO_STRICT_VALIDATION",
        "HIGH",
        (
            "Le schéma premium actif ne contient pas "
            "de validation croisée stricte."
        ),
    )


# ============================================================
# 11. PROFILS LIÉS À UNE FAMILLE PRODUIT
# ============================================================

product_tokens = [
    "iC60",
    "NG125",
    "C120",
    "C60",
    "product_family",
    "device_family",
    "catalog",
]

product_specific = any(
    token in engine
    for token in product_tokens
)

if not product_specific:

    add_finding(
        findings,
        "ACTIVE_ENGINE_NOT_PRODUCT_SPECIFIC",
        "CRITICAL",
        (
            "Le moteur actif utilise des profils génériques "
            "au lieu d'une famille produit constructeur "
            "réellement sélectionnée."
        ),
    )


# ============================================================
# 12. COHÉRENCE DES DURÉES DE DÉFAUT
# ============================================================

duration_lines = line_hits(
    ENGINE,
    [
        r"fault_duration_s",
        r"effective_fault_duration_s",
        r"estimate_fault_clearing_time_s",
        r"design_fault_duration_s",
    ],
)

if (
    "effective_fault_duration_s" in engine
    and "estimate_fault_clearing_time_s" in engine
):

    add_finding(
        findings,
        "ACTIVE_FAULT_DURATION_AMBIGUOUS",
        "CRITICAL",
        (
            "La durée de calcul thermique du câble "
            "et le temps estimé de coupure sont encore "
            "mélangés dans le moteur actif."
        ),
        duration_lines,
    )


# ============================================================
# 13. IMAGES DES COURBES
# ============================================================

asset_dir = (
    ROOT
    / "frontend"
    / "public"
    / "engineering"
    / "tripping-curves"
)

required_images = [
    "iec60898-ac-bcd.png",
    "iec60947-ac-bcd.png",
    "iec60947-ac-zk.png",
    "iec60947-ac-ma.png",
    "iec60947-dc-bcd.png",
    "iec60947-dc-zk.png",
    "coordination-inrush-bcd.png",
]

missing_images = [
    image
    for image in required_images
    if not (asset_dir / image).exists()
]

if missing_images:

    add_finding(
        findings,
        "ACTIVE_CURVE_IMAGES_MISSING",
        "HIGH",
        (
            "Certaines images des courbes constructeur "
            "sont absentes."
        ),
        missing_images,
    )


# ============================================================
# 14. CLASSEMENT
# ============================================================

severity_order = {
    "BLOCKER": 0,
    "CRITICAL": 1,
    "HIGH": 2,
    "MEDIUM": 3,
    "LOW": 4,
}

findings.sort(
    key=lambda item: severity_order.get(
        item["severity"],
        99,
    )
)


# ============================================================
# 15. VERDICT
# ============================================================

if any(
    item["severity"] == "BLOCKER"
    for item in findings
):

    verdict = "BLOCKED"

elif any(
    item["severity"] == "CRITICAL"
    for item in findings
):

    verdict = "FINAL_AUTOMATION_PATCH_REQUIRED"

else:

    verdict = "READY"


# ============================================================
# 16. RAPPORT JSON
# ============================================================

report = {
    "project_root": str(ROOT),
    "generated_at": STAMP,
    "verdict": verdict,

    "active_files": {
        name: str(path)
        for name, path in FILES.items()
    },

    "backend_markers": backend_markers,

    "catalog_files": [
        str(path.relative_to(ROOT))
        for path in catalog_files
    ],

    "findings": findings,
}

json_path = (
    REPORT_DIR
    / "active_only_audit.json"
)

txt_path = (
    REPORT_DIR
    / "active_only_audit.txt"
)

json_path.write_text(
    json.dumps(
        report,
        indent=2,
        ensure_ascii=False,
    ),
    encoding="utf-8",
)


# ============================================================
# 17. RAPPORT TEXTE
# ============================================================

lines = [
    "AUDIT ACTIF UNIQUEMENT - BLOC 4 PROTECTION ENGINEERING",
    "=" * 72,
    f"Verdict : {verdict}",
    "",
    "FICHIERS ACTIFS",
]

for name, path in FILES.items():

    lines.append(
        f"- {name}: {path}"
    )

lines.extend(
    [
        "",
        "CHAÎNE BACKEND ACTIVE",
    ]
)

for marker, present in backend_markers.items():

    lines.append(
        f"- {marker}: "
        f"{'OK' if present else 'MISSING'}"
    )

lines.extend(
    [
        "",
        "CONSTATS RÉELS",
    ]
)

if not findings:

    lines.append(
        "- Aucun défaut critique détecté."
    )

else:

    for item in findings:

        lines.append(
            f"- [{item['severity']}] {item['code']}"
        )

        lines.append(
            f"  {item['message']}"
        )

        if item["evidence"]:

            lines.append(
                f"  Preuve: {item['evidence']}"
            )

lines.extend(
    [
        "",
        "CONCLUSION",
        (
            "Les anciens fichiers backup ne sont plus "
            "analysés comme code actif."
        ),
        (
            "Le prochain patch doit être construit "
            "uniquement sur les quatre fichiers actifs."
        ),
        "",
        f"Rapport TXT : {txt_path}",
        f"Rapport JSON: {json_path}",
    ]
)

txt_path.write_text(
    "\n".join(lines),
    encoding="utf-8",
)

print(
    "\n".join(lines)
)
