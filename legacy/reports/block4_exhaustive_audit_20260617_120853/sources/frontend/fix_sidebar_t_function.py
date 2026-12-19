from pathlib import Path

p = Path("components/navigation/engineering-sidebar.tsx")
s = p.read_text(encoding="utf-8")

s = s.replace(
't("Plateforme d’ingénierie", "Engineering Platform")',
't("engineering.platform")'
)

p.write_text(s, encoding="utf-8")
print("SIDEBAR_T_FUNCTION_FIXED_OK")
