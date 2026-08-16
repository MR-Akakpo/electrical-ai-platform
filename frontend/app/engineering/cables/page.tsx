import { PremiumCableSizingForm } from "@/components/engineering/forms/premium-cable-sizing-form"
import { LanguageProvider } from "@/context/language-context"

export default function CableSizingPage() {
  return (
    <LanguageProvider>
      <main className="min-h-screen bg-slate-50 px-3 py-4 sm:px-5 lg:px-6 xl:px-8">
        <div className="mx-auto w-full max-w-[1800px]">
          <PremiumCableSizingForm />
        </div>
      </main>
    </LanguageProvider>
  )
}
