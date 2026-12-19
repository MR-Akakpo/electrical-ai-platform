"use client"

import {
  createContext,
  useContext,
  useState,
  ReactNode,
} from "react"

import { translations } from "@/i18n/translations"

type Language = "fr" | "en"

type TranslationKey = string

type LanguageContextType = {
  language: Language
  setLanguage: (language: Language) => void
  t: (key: TranslationKey) => string
}

const LanguageContext =
  createContext<LanguageContextType | null>(null)

function resolveTranslation(
  language: Language,
  key: string
): string {
  const parts = key.split(".")

  let current: any = translations[language]

  for (const part of parts) {
    current = current?.[part]
  }

  if (typeof current === "string") {
    return current
  }

  return key
}

export function LanguageProvider({
  children,
}: {
  children: ReactNode
}) {
  const [language, setLanguage] =
    useState<Language>("fr")

  function t(key: string) {
    return resolveTranslation(language, key)
  }

  return (
    <LanguageContext.Provider
      value={{
        language,
        setLanguage,
        t,
      }}
    >
      {children}
    </LanguageContext.Provider>
  )
}

export function useLanguage() {
  const context = useContext(LanguageContext)

  if (!context) {
    throw new Error(
      "useLanguage must be used inside LanguageProvider"
    )
  }

  return context
}
