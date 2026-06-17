from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_protection_icu_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8")

s = s.replace(
'''            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=thermal_fault_current_ka,
            )
''',
'''            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=effective_icc_amont_ka,
            )
'''
)

s = s.replace(
'''                "fault_current_ka": fault_current_ka,
                "thermal_fault_current_ka": thermal_fault_current_ka,
''',
'''                "fault_current_ka": fault_current_ka,
                "protection_fault_current_ka": effective_icc_amont_ka,
                "thermal_fault_current_ka": thermal_fault_current_ka,
                "cable_thermal_fault_current_ka": thermal_fault_current_ka,
'''
)

p.write_text(s, encoding="utf-8")
print("PROTECTION_ICU_USES_ICC_AMONT_OK")
print("Backup:", backup)
