from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_margin_policy_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# ampacity_comfort_ok ne doit plus être bloquant.
# La conformité dépend de ampacity_ok, voltage_drop_ok, short_circuit_ok, protection_ok.
s = s.replace(
'''                compliant = all([
                    checks["ampacity_ok"],
                    checks["ampacity_comfort_ok"],
                    checks["voltage_drop_ok"],
                    checks["short_circuit_ok"],
                    checks["protection_ok"],
                ])''',
'''                compliant = all([
                    checks["ampacity_ok"],
                    checks["voltage_drop_ok"],
                    checks["short_circuit_ok"],
                    checks["protection_ok"],
                ])'''
)

s = s.replace(
'''                compliant = (
                    checks["ampacity_ok"]
                    and checks["ampacity_comfort_ok"]
                    and checks["voltage_drop_ok"]
                    and checks["short_circuit_ok"]
                    and checks["protection_ok"]
                )''',
'''                compliant = (
                    checks["ampacity_ok"]
                    and checks["voltage_drop_ok"]
                    and checks["short_circuit_ok"]
                    and checks["protection_ok"]
                )'''
)

p.write_text(s, encoding="utf-8")

print("ENGINE_MARGIN_POLICY_FIXED_OK")
print("Backup:", backup)
