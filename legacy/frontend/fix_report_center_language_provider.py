from pathlib import Path

p = Path("app/engineering/report-center/page.tsx")
s = p.read_text(encoding="utf-8")

if "LanguageProvider" not in s:
    s = 'import { LanguageProvider } from "@/context/language-context"\n' + s

if "return (" in s and "<LanguageProvider>" not in s:
    s = s.replace("return (", "return (\n    <LanguageProvider>", 1)
    s = s.replace("\n  )\n}", "\n    </LanguageProvider>\n  )\n}", 1)

p.write_text(s, encoding="utf-8")
print("REPORT_CENTER_LANGUAGE_PROVIDER_FIXED_OK")
