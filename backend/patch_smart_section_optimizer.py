from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_smart_optimizer.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8")

# 1) Ajouter des règles de confort BE : Iz et chute de tension
s = s.replace(
'''            checks = {
                "ampacity_ok": corrected_total >= required_current,
                "voltage_drop_ok": vd["voltage_drop_percent"] <= max_voltage_drop_percent,
                "short_circuit_ok": True,
                "protection_ok": protection["compliant"],
            }
''',
'''            ampacity_margin_ratio = (
                corrected_total / required_current if required_current > 0 else 0
            )
            voltage_drop_usage_ratio = (
                vd["voltage_drop_percent"] / max_voltage_drop_percent
                if max_voltage_drop_percent > 0 else 1
            )

            checks = {
                "ampacity_ok": corrected_total >= required_current,
                "ampacity_comfort_ok": ampacity_margin_ratio >= 1.10,
                "voltage_drop_ok": vd["voltage_drop_percent"] <= max_voltage_drop_percent,
                "voltage_drop_comfort_ok": voltage_drop_usage_ratio <= 0.90,
                "short_circuit_ok": True,
                "protection_ok": protection["compliant"],
            }
'''
)

# 2) Rejets confort
s = s.replace(
'''            if not checks["ampacity_ok"]:
                rejection_reasons.append("Iz corrige total insuffisant")
            if not checks["voltage_drop_ok"]:
                rejection_reasons.append("Chute de tension superieure Ã  la limite")
''',
'''            if not checks["ampacity_ok"]:
                rejection_reasons.append("Iz corrige total insuffisant")
            elif not checks["ampacity_comfort_ok"]:
                rejection_reasons.append("Marge Iz insuffisante : viser Iz >= 1.10 x Ib")

            if not checks["voltage_drop_ok"]:
                rejection_reasons.append("Chute de tension superieure a la limite")
            elif not checks["voltage_drop_comfort_ok"]:
                rejection_reasons.append("Chute de tension trop proche de la limite : viser <= 90% de la limite")
'''
)

# 3) Ajouter marges dans option
s = s.replace(
'''                "voltage_drop_percent": vd["voltage_drop_percent"],
                "voltage_drop_details": vd,
''',
'''                "voltage_drop_percent": vd["voltage_drop_percent"],
                "voltage_drop_usage_percent": round(voltage_drop_usage_ratio * 100, 2),
                "ampacity_margin_ratio": round(ampacity_margin_ratio, 3),
                "ampacity_margin_percent": round((ampacity_margin_ratio - 1) * 100, 2),
                "voltage_drop_details": vd,
'''
)

# 4) Optimisation : cuivre total d'abord, puis éviter trop gros mono, puis parallèles
old = '''    compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item["optimization_score"],
            item["parallel_count"],
            item["section_mm2"],
        )
    )
'''

new = '''    compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item["equivalent_section_mm2"],
            0 if item["parallel_count"] == 1 and item["section_mm2"] <= 240 else 1,
            item["parallel_count"],
            item["section_mm2"],
        )
    )
'''

if old not in s:
    raise SystemExit("BLOC_SORT_COMPLIANT_OPTIONS_NON_TROUVE")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("SMART_OPTIMIZER_PATCH_OK")
print("Backup:", backup)
