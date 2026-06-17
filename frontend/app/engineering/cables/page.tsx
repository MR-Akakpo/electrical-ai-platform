import { PremiumCableSizingForm } from "@/components/engineering/forms/premium-cable-sizing-form"
import { LanguageProvider } from "@/context/language-context"

export default function CableSizingPage() {
  return (
    <LanguageProvider>
      <main className="min-h-screen bg-slate-50 p-8">
        <PremiumCableSizingForm />
      </main>
    </LanguageProvider>
  )
}
