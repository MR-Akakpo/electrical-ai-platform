from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_final_compliance_logic_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = '''                "compliant": all(checks.values()) and len(rejection_reasons) == 0,'''

new = '''                "compliant": all([
                    checks["ampacity_ok"],
                    checks["voltage_drop_ok"],
                    checks["short_circuit_ok"],
                    checks["protection_ok"],
                ]) and len(rejection_reasons) == 0,'''

if old not in s:
    raise SystemExit("COMPLIANCE_ALL_CHECKS_LINE_NOT_FOUND")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")

print("FINAL_COMPLIANCE_LOGIC_FIXED_OK")
print("Backup:", backup)
