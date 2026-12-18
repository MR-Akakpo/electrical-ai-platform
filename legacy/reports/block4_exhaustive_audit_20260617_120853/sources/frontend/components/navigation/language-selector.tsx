"use client"

import { useLanguage } from "@/context/language-context"

const languages = [
  {
    code: "fr",
    label: "FR",
    name: "Français",
  },
  {
    code: "en",
    label: "EN",
    name: "English",
  },
] as const

export function LanguageSelector() {
  const { language, setLanguage } = useLanguage()

  return (
    <div className="flex items-center gap-1 rounded-full border border-slate-200 bg-white p-1 shadow-sm">
      {languages.map((item) => (
        <button
          key={item.code}
          onClick={() => setLanguage(item.code)}
          className={`rounded-full px-3 py-1.5 text-xs font-bold transition ${
            language === item.code
              ? "bg-blue-600 text-white"
              : "text-slate-500 hover:bg-slate-100"
          }`}
          title={item.name}
        >
          {item.label}
        </button>
      ))}
    </div>
  )
}
