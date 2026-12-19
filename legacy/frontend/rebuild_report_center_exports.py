from pathlib import Path
import re

p = Path("app/engineering/report-center/page.tsx")
s = p.read_text(encoding="utf-8")

# 1) Remplacer TOUTES les fonctions export default existantes par fonctions internes
s = re.sub(
    r'export default function\s+([A-Za-z0-9_]+)\s*\(',
    r'function ReportCenterContent(',
    s
)

# 2) Supprimer les wrappers ReportCenterPage ajoutés en doublon
s = re.sub(
    r'\nfunction ReportCenterContent\(\)\s*\{\s*return\s*\(\s*<LanguageProvider>[\s\S]*?</LanguageProvider>\s*\)\s*\}',
    '',
    s
)

s = re.sub(
    r'\nexport default function ReportCenterPage\(\)\s*\{[\s\S]*?\n\}',
    '',
    s
)

# 3) Garder une seule fonction contenu
s = re.sub(
    r'function ReportCenterContent\(\)',
    'function ReportCenterContent()',
    s,
    count=1
)

# 4) Ajouter un seul export default final
s = s.rstrip() + '''

export default function ReportCenterPage() {
  return (
    <LanguageProvider>
      <ReportCenterContent />
    </LanguageProvider>
  )
}
'''

p.write_text(s, encoding="utf-8")
print("REPORT_CENTER_EXPORTS_REBUILT_OK")
