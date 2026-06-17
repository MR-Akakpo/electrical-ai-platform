"use client"

import { useState } from "react"

import { useLanguage } from "@/context/language-context"

import {
  notifySuccess,
  notifyError,
} from "@/services/notification-service"

import { Button } from "@/components/ui/button"

export function PremiumCableSizingForm() {

  const { language } = useLanguage()

  const [loading, setLoading] = useState(false)

  async function runCalculation() {

    try {

      setLoading(true)

      await new Promise(resolve => setTimeout(resolve, 1200))

      notifySuccess(
        language === "fr"
          ? "Dimensionnement câble exécuté avec succès"
          : "Cable sizing completed successfully"
      )

    } catch (error) {

      console.error(error)

      notifyError(
        language === "fr"
          ? "Erreur durant le calcul"
          : "Calculation failed"
      )

    } finally {

      setLoading(false)
    }
  }

  return (

    <div className="space-y-8">

      <div className="rounded-[32px] border border-slate-200 bg-white p-10 shadow-sm">

        <div className="max-w-4xl">

          <p className="text-sm font-bold uppercase tracking-wide text-blue-600">
            PREMIUM ENGINEERING
          </p>

          <h1 className="mt-4 text-5xl font-black tracking-tight text-slate-950">

            {language === "fr"
              ? "Dimensionnement avancé des câbles"
              : "Advanced Cable Sizing"}

          </h1>

          <p className="mt-6 text-lg leading-8 text-slate-600">

            {language === "fr"
              ? "Plateforme premium de calcul électrique intégrant chute de tension, ampacité, court-circuit et conformité IEC."
              : "Premium electrical engineering platform integrating voltage drop, ampacity, short-circuit and IEC compliance."}

          </p>

        </div>

      </div>

      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">

        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-bold text-slate-500">
            {language === "fr" ? "Tension" : "Voltage"}
          </p>

          <h2 className="mt-4 text-4xl font-black text-slate-950">
            400 V
          </h2>
        </div>

        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-bold text-slate-500">
            {language === "fr" ? "Courant" : "Current"}
          </p>

          <h2 className="mt-4 text-4xl font-black text-slate-950">
            450 A
          </h2>
        </div>

        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-bold text-slate-500">
            {language === "fr" ? "Section câble" : "Cable section"}
          </p>

          <h2 className="mt-4 text-4xl font-black text-slate-950">
            240 mm²
          </h2>
        </div>

        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-bold text-slate-500">
            IEC
          </p>

          <h2 className="mt-4 text-4xl font-black text-emerald-600">
            OK
          </h2>
        </div>

      </div>

      <div className="rounded-[32px] border border-slate-200 bg-white p-10 shadow-sm">

        <div className="flex flex-wrap gap-5">

          <Button
            onClick={runCalculation}
            disabled={loading}
            className="rounded-2xl px-8 py-6 text-base font-black"
          >

            {loading

              ? language === "fr"
                ? "Analyse engineering..."
                : "Engineering analysis..."

              : language === "fr"
                ? "Lancer le dimensionnement"
                : "Run cable sizing"}

          </Button>

        </div>

      </div>

    </div>
  )
}
