from pathlib import Path

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

s = s.replace(
'''                  label="cosφ"
                  value={formData.power_factor}''',
'''                  label="cosφ"
                  unit=""
                  value={formData.power_factor}'''
)

s = s.replace(
'''                    label="η"
                    value={formData.efficiency}''',
'''                    label="η"
                    unit=""
                    value={formData.efficiency}'''
)

p.write_text(s, encoding="utf-8")
print("BLOC1_UNIT_PROPS_FIXED_OK")
