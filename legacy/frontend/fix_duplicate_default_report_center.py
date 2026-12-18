from pathlib import Path
import re

p = Path("app/engineering/report-center/page.tsx")
s = p.read_text(encoding="utf-8")

# Supprimer tous les wrappers export default ReportCenterPage en fin de fichier
s = re.sub(
    r'\nexport default function ReportCenterPage\(\)\s*\{[\s\S]*?\n\}',
    '',
    s
)

# S'assurer que le contenu interne n'est pas export default
s = s.replace("export default function ReportCenterContent()", "function ReportCenterContent()")
s = s.replace("export default function ReportCenterPage()", "function ReportCenterContent()")

# Ajouter un seul wrapper propre
s = s.rstrip() + r'''

export default function ReportCenterPage() {
  return (
    <LanguageProvider>
      <ReportCenterContent />
    </LanguageProvider>
  )
}
'''

p.write_text(s, encoding="utf-8")
print("DUPLICATE_DEFAULT_EXPORT_FIXED_OK")
