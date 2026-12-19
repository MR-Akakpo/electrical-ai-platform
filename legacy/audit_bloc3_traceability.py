from pathlib import Path
import re
import json

FIELDS = [
    "equipment_type",
    "load_behavior",
    "criticality",
    "duty_mode",
    "inrush_current_multiplier",
    "thdi_percent",
    "redundancy",
    "load_type",
]

ROOTS = ["frontend", "backend"]

print("="*100)
print("AUDIT_TRAÇABILITÉ_BLOC3_LOAD_ENGINEERING")
print("="*100)

report = {}

for field in FIELDS:
    report[field] = {
        "frontend_occurrences": [],
        "backend_schema_occurrences": [],
        "backend_engine_occurrences": [],
        "api_occurrences": [],
        "other_backend_occurrences": [],
    }

for root_name in ROOTS:
    root = Path(root_name)
    if not root.exists():
        continue

    for p in root.rglob("*"):
        if p.suffix.lower() not in [".tsx", ".ts", ".py", ".json"]:
            continue

        try:
            lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            continue

        for i, line in enumerate(lines, start=1):
            for field in FIELDS:
                if field in line:
                    item = {
                        "file": str(p),
                        "line": i,
                        "content": line.strip()
                    }

                    path = str(p).replace("\\", "/").lower()

                    if path.startswith("frontend/"):
                        report[field]["frontend_occurrences"].append(item)
                    elif "/schemas/" in path:
                        report[field]["backend_schema_occurrences"].append(item)
                    elif "cable_sizing_premium_engine.py" in path:
                        report[field]["backend_engine_occurrences"].append(item)
                    elif "/api/" in path or "/routes/" in path:
                        report[field]["api_occurrences"].append(item)
                    else:
                        report[field]["other_backend_occurrences"].append(item)

# Résumé lisible
for field, data in report.items():
    print("\n" + "="*100)
    print(f"FIELD: {field}")
    print("="*100)

    for category, items in data.items():
        print(f"\n{category}: {len(items)} occurrence(s)")
        for it in items[:25]:
            print(f"- {it['file']}:{it['line']} -> {it['content']}")

# Analyse automatique
print("\n" + "="*100)
print("CLASSIFICATION_PROVISOIRE")
print("="*100)

for field, data in report.items():
    frontend = len(data["frontend_occurrences"])
    schema = len(data["backend_schema_occurrences"])
    engine = len(data["backend_engine_occurrences"])
    api = len(data["api_occurrences"])
    other = len(data["other_backend_occurrences"])

    if engine > 0:
        status = "CALCUL / MOTEUR"
    elif schema > 0 or api > 0:
        status = "TRANSMIS API / SCHÉMA MAIS PAS VISIBLEMENT UTILISÉ MOTEUR"
    elif frontend > 0:
        status = "FRONTEND SEULEMENT / POSSIBLEMENT DÉCORATIF"
    else:
        status = "NON TROUVÉ"

    print(f"{field}: {status} | frontend={frontend}, schema={schema}, api={api}, engine={engine}, other_backend={other}")

# Sauvegarde JSON
out = Path("audit_bloc3_traceability_report.json")
out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

print("\nAUDIT_BLOC3_TRACEABILITY_DONE")
print("Rapport JSON:", out)
