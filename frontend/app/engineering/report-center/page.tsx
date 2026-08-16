"use client"

import { LanguageProvider } from "@/context/language-context"
import { useEffect, useState } from "react"

import { DashboardLayout } from "@/components/layout/dashboard-layout"
import { useLanguage } from "@/context/language-context"
import {
  fetchEngineeringDocuments,
  type EngineeringDocument,
} from "@/services/document-repository-service"

import {
  FileText,
  ShieldCheck,
  Zap,
  BrainCircuit,
  RefreshCw,
} from "lucide-react"

const reportTemplates = [
  {
    icon: FileText,
    color: "from-blue-600 to-cyan-500",
  },
  {
    icon: ShieldCheck,
    color: "from-emerald-500 to-teal-500",
  },
  {
    icon: Zap,
    color: "from-orange-500 to-rose-500",
  },
  {
    icon: BrainCircuit,
    color: "from-violet-600 to-fuchsia-500",
  },
]

function ReportCenterContent() {
  const { language, t } = useLanguage()

  const [documents, setDocuments] =
    useState<EngineeringDocument[]>([])

  const [loadingDocuments, setLoadingDocuments] =
    useState(true)

  async function loadDocuments() {
    try {
      setLoadingDocuments(true)

      const response =
        await fetchEngineeringDocuments()

      setDocuments(
        response.documents || []
      )

    } catch (error) {

      console.error(error)

    } finally {

      setLoadingDocuments(false)
    }
  }

  useEffect(() => {
    let cancelled = false

    void fetchEngineeringDocuments()
      .then((response) => {
        if (!cancelled) {
          setDocuments(response.documents || [])
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          console.error(error)
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoadingDocuments(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  return (
    <DashboardLayout>

      <div className="space-y-10">

        <div className="relative overflow-hidden rounded-[32px] border border-slate-200 bg-gradient-to-br from-slate-950 via-slate-900 to-blue-950 p-10 text-white shadow-2xl">

          <div className="absolute right-0 top-0 h-72 w-72 rounded-full bg-cyan-500/20 blur-3xl" />

          <div className="relative z-10">

            <p className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-2 text-xs font-bold uppercase tracking-[0.3em] text-cyan-200 backdrop-blur">
              <FileText className="h-4 w-4" />
              REPORT CENTER
            </p>

            <h1 className="mt-6 text-5xl font-black leading-tight tracking-tight">
              {t("reports.title")}
            </h1>

            <p className="mt-6 max-w-4xl text-lg leading-8 text-slate-300">
              {t("reports.subtitle")}
            </p>

          </div>
        </div>

        <div className="grid gap-6 xl:grid-cols-4">

          {reportTemplates.map((item, index) => {

            const Icon = item.icon

            return (

              <div
                key={index}
                className={`rounded-[28px] bg-gradient-to-br ${item.color} p-7 text-white shadow-xl`}
              >

                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white/15 backdrop-blur">
                  <Icon className="h-7 w-7" />
                </div>

                <h2 className="mt-6 text-2xl font-black">

                  {index === 0 &&
                    (language === "fr"
                      ? "Rapports d’audit"
                      : "Audit Reports")}

                  {index === 1 &&
                    (language === "fr"
                      ? "Conformité"
                      : "Compliance")}

                  {index === 2 &&
                    (language === "fr"
                      ? "Études électriques"
                      : "Electrical Studies")}

                  {index === 3 &&
                    (language === "fr"
                      ? "Rapports IA"
                      : "AI Reports")}

                </h2>

                <p className="mt-3 text-sm leading-6 text-white/80">

                  {language === "fr"
                    ? "Exports engineering premium avec conformité et traçabilité."
                    : "Premium engineering exports with compliance and traceability."}

                </p>

              </div>
            )
          })}
        </div>

        <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">

          <div className="flex flex-wrap items-center justify-between gap-4">

            <div>

              <p className="text-sm font-bold uppercase tracking-wide text-blue-600">
                {t("reports.repository")}
              </p>

              <h2 className="mt-2 text-3xl font-black text-slate-950">
                {t("reports.generatedDocuments")}
              </h2>

            </div>

            <button
              onClick={loadDocuments}
              className="inline-flex items-center gap-2 rounded-2xl border border-slate-200 px-5 py-3 text-sm font-bold text-slate-700"
            >
              <RefreshCw className="h-4 w-4" />
              {t("common.refresh")}
            </button>

          </div>

          <div className="mt-8 overflow-x-auto">

            {loadingDocuments ? (

              <div className="rounded-2xl bg-slate-100 p-6 text-sm font-semibold text-slate-600">
                {t("common.loading")}
              </div>

            ) : documents.length === 0 ? (

              <div className="rounded-2xl bg-slate-100 p-6 text-sm font-semibold text-slate-600">

                {language === "fr"
                  ? "Aucun document engineering généré."
                  : "No engineering document generated."}

              </div>

            ) : (

              <table className="min-w-full overflow-hidden rounded-2xl">

                <thead className="bg-slate-950 text-white">

                  <tr>
                    <th className="px-5 py-4 text-left text-sm font-bold">
                      Study Type
                    </th>

                    <th className="px-5 py-4 text-left text-sm font-bold">
                      {t("common.project")}
                    </th>

                    <th className="px-5 py-4 text-left text-sm font-bold">
                      Title
                    </th>

                    <th className="px-5 py-4 text-left text-sm font-bold">
                      {t("common.version")}
                    </th>

                    <th className="px-5 py-4 text-left text-sm font-bold">
                      {t("common.status")}
                    </th>

                    <th className="px-5 py-4 text-left text-sm font-bold">
                      Generated
                    </th>
                  </tr>

                </thead>

                <tbody>

                  {documents.map((doc, index) => (

                    <tr
                      key={index}
                      className="border-b border-slate-100 bg-white hover:bg-slate-50"
                    >

                      <td className="px-5 py-4 text-sm font-semibold text-slate-700">
                        {doc.study_type}
                      </td>

                      <td className="px-5 py-4 text-sm text-slate-600">
                        {doc.project_name}
                      </td>

                      <td className="px-5 py-4 text-sm text-slate-600">
                        {doc.title}
                      </td>

                      <td className="px-5 py-4 text-sm text-slate-600">
                        {doc.version}
                      </td>

                      <td className="px-5 py-4">

                        <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-700">
                          {doc.status}
                        </span>

                      </td>

                      <td className="px-5 py-4 text-sm text-slate-600">
                        {doc.generated_at}
                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

            )}

          </div>

        </div>

      </div>

    </DashboardLayout>
  )
}

export default function ReportCenterPage() {
  return (
    <LanguageProvider>
      <ReportCenterContent />
    </LanguageProvider>
  )
}
