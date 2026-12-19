from pathlib import Path

p = Path("app/engineering/report-center/page.tsx")
s = p.read_text(encoding="utf-8")

# Enlever tous les "use client" existants et imports LanguageProvider mal placés
s = s.replace('"use client"\n\n', "")
s = s.replace('"use client"\n', "")
s = s.replace('import { LanguageProvider } from "@/context/language-context"\n', "")

# Remettre proprement
s = '"use client"\n\nimport { LanguageProvider } from "@/context/language-context"\n' + s

p.write_text(s, encoding="utf-8")
print("USE_CLIENT_ORDER_FIXED_OK")
