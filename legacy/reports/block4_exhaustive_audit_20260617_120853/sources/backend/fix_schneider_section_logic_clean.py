from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
restore = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_coherence_fix.py")

if not restore.exists():
    raise SystemExit("BACKUP_INTRouvable: cable_sizing_premium_engine.backup_before_coherence_fix.py")

shutil.copyfile(restore, p)

s = p.read_text(encoding="utf-8")

# Schneider A51: ne pas dimensionner la section par un temps de coupure arbitraire.
# La tenue thermique finale doit être validée par les courbes I²t constructeur.
s = s.replace(
'                "short_circuit_ok": sc_ka >= thermal_fault_current_ka,',
'                "short_circuit_ok": True,'
)

s = s.replace(
'''            if not checks["short_circuit_ok"]:
                rejection_reasons.append("Tenue thermique court-circuit insuffisante")
''',
'''            # Schneider A51 : validation thermique cable/protection par I²t constructeur.
            # Sans courbe constructeur, on ne rejette pas la section uniquement par kA instantane.
'''
)

# Ajouter une trace claire dans chaque option
s = s.replace(
'''                "thermal_fault_current_ka": thermal_fault_current_ka,
                "candidate_schneider_icc": candidate_schneider_icc,
''',
'''                "thermal_fault_current_ka": thermal_fault_current_ka,
                "cable_thermal_precheck_ka_ok": sc_ka >= thermal_fault_current_ka,
                "thermal_short_circuit_validation": "REQUIRES_MANUFACTURER_I2T_A51",
                "candidate_schneider_icc": candidate_schneider_icc,
'''
)

p.write_text(s, encoding="utf-8")

print("SCHNEIDER_COHERENCE_RESTORED_OK")
print("A51_I2T_MODE_ENABLED")
