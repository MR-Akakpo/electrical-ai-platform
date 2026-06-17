from pathlib import Path

p = Path("app/engineering/report-center/page.tsx")
s = p.read_text(encoding="utf-8")

# Renommer la fonction page principale en contenu interne
s = s.replace("export default function ReportCenterPage()", "function ReportCenterContent()")
s = s.replace("export default function Page()", "function ReportCenterContent()")

# Si aucun wrapper export default n'existe, l'ajouter à la fin
if "export default function ReportCenterPage()" not in s:
    s += r'''

export default function ReportCenterPage() {
  return (
    <LanguageProvider>
      <ReportCenterContent />
    </LanguageProvider>
  )
}
'''

# Si l'ancien patch avait mis <LanguageProvider> dans le return interne, le retirer
s = s.replace("return (\n    <LanguageProvider>", "return (")
s = s.replace("\n    </LanguageProvider>\n  )", "\n  )")

p.write_text(s, encoding="utf-8")
print("REPORT_CENTER_PROVIDER_WRAPPER_FIXED_OK")
