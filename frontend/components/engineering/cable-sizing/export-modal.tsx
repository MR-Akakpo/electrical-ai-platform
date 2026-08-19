"use client"

import { ChangeEvent, useMemo, useState } from "react"

type ExportModalProps = {
  isOpen?: boolean
  open?: boolean
  visible?: boolean
  show?: boolean
  onClose?: () => void
  onOpenChange?: (open: boolean) => void
  results?: unknown
  result?: unknown
  data?: unknown
  formData?: unknown
  language?: string
  [key: string]: unknown
}

type ReportForm = {
  report_title: string
  project_name: string
  site_name: string
  reference: string
  study_company: string
  client_company: string
  prepared_by: string
  report_date: string
  file_name: string
  language: "fr" | "en"
}

const API_URL = "http://127.0.0.1:8000"
const H110ZZI_V1G_MARKER = "H1.10ZZI_V1G_PDF_REPORT_INTERNATIONAL_BE_UPGRADE"

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

function defaultForm(language?: string): ReportForm {
  const lang = String(language || "fr").toLowerCase().startsWith("en") ? "en" : "fr"
  return {
    report_title: lang === "fr" ? "Rapport détaillé de dimensionnement câble" : "Detailed cable sizing report",
    project_name: "",
    site_name: "",
    reference: "",
    study_company: "",
    client_company: "",
    prepared_by: "",
    report_date: todayIso(),
    file_name: "rapport_dimensionnement_cable",
    language: lang,
  }
}

function readFileAsDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result || ""))
    reader.onerror = () => reject(reader.error || new Error("File read failed"))
    reader.readAsDataURL(file)
  })
}

function sanitizeFileName(value: string) {
  return (value || "rapport_dimensionnement_cable")
    .replace(/[^a-zA-Z0-9_.-]+/g, "_")
    .replace(/^[_\-.]+|[_\-.]+$/g, "") || "rapport_dimensionnement_cable"
}

async function postPdfWithFallback(payload: unknown): Promise<Blob> {
  const endpoints = [
    `${API_URL}/premium-report/cable-sizing/pdf`,
    `${API_URL}/premium-report/cable-sizing/report/pdf`,
    `${API_URL}/premium-cable-sizing/report/pdf`,
  ]
  let lastError = ""
  for (const endpoint of endpoints) {
    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })
      if (response.ok) return await response.blob()
      lastError = `${endpoint} -> HTTP ${response.status}`
    } catch (error) {
      lastError = `${endpoint} -> ${String(error)}`
    }
  }
  throw new Error(lastError || "PDF endpoint unavailable")
}

function Field({ label, value, onChange, placeholder }: { label: string; value: string; onChange: (value: string) => void; placeholder?: string }) {
  return (
    <label className="space-y-1.5">
      <span className="text-[11px] font-black uppercase tracking-[0.16em] text-slate-600">{label}</span>
      <input
        value={value}
        placeholder={placeholder}
        onChange={(event) => onChange(event.target.value)}
        className="h-11 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-900 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
      />
    </label>
  )
}

function LogoInput({ label, onChange, fileName }: { label: string; fileName: string; onChange: (event: ChangeEvent<HTMLInputElement>) => void }) {
  return (
    <label className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-4 transition hover:border-blue-300 hover:bg-blue-50/50">
      <span className="block text-[11px] font-black uppercase tracking-[0.16em] text-slate-600">{label}</span>
      <span className="mt-1 block text-xs font-semibold text-slate-500">PNG/JPG/WebP · optionnel</span>
      <input type="file" accept="image/png,image/jpeg,image/jpg,image/webp" onChange={onChange} className="mt-3 block w-full text-xs text-slate-600" />
      {fileName ? <span className="mt-2 block text-xs font-bold text-emerald-700">{fileName}</span> : null}
    </label>
  )
}

export function ExportModal({ isOpen, open, visible, show, onClose, onOpenChange, results, result, data, formData, language = "fr" }: ExportModalProps) {
  const source = results ?? result ?? data ?? null
  const displayed = isOpen ?? open ?? visible ?? show ?? true
  const [form, setForm] = useState<ReportForm>(() => defaultForm(language))
  const [studyLogo, setStudyLogo] = useState<string>("")
  const [clientLogo, setClientLogo] = useState<string>("")
  const [studyLogoName, setStudyLogoName] = useState<string>("")
  const [clientLogoName, setClientLogoName] = useState<string>("")
  const [isGenerating, setIsGenerating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const isFr = form.language === "fr"
  const canGenerate = useMemo(() => Boolean(source && !isGenerating), [source, isGenerating])

  if (!displayed) return null

  const close = () => {
    onOpenChange?.(false)
    onClose?.()
  }

  const update = (key: keyof ReportForm, value: string) => {
    setForm((current) => ({ ...current, [key]: value } as ReportForm))
  }

  const handleLogo = async (event: ChangeEvent<HTMLInputElement>, kind: "study" | "client") => {
    const file = event.target.files?.[0]
    if (!file) return
    if (file.size > 2_500_000) {
      setError(isFr ? "Logo trop volumineux. Limite conseillée : 2,5 Mo." : "Logo too large. Recommended limit: 2.5 MB.")
      return
    }
    try {
      const dataUrl = await readFileAsDataUrl(file)
      if (kind === "study") {
        setStudyLogo(dataUrl)
        setStudyLogoName(file.name)
      } else {
        setClientLogo(dataUrl)
        setClientLogoName(file.name)
      }
      setError(null)
    } catch {
      setError(isFr ? "Impossible de lire le logo sélectionné." : "Unable to read selected logo.")
    }
  }

  const generate = async () => {
    if (!source) return
    setIsGenerating(true)
    setError(null)
    try {
      const metadata = {
        ...form,
        report_title: form.report_title || (isFr ? "Rapport détaillé de dimensionnement câble" : "Detailed cable sizing report"),
        project_name: form.project_name || (isFr ? "Projet non renseigné" : "Project not provided"),
        file_name: sanitizeFileName(form.file_name || form.project_name || "rapport_dimensionnement_cable"),
        report_language: form.language,
      }
      const payload = {
        marker: H110ZZI_V1G_MARKER,
        metadata,
        language: form.language,
        formData,
        logos: {
          study_company_logo_data_url: studyLogo || null,
          client_logo_data_url: clientLogo || null,
        },
        results: source,
      }
      const blob = await postPdfWithFallback(payload)
      const url = URL.createObjectURL(blob)
      const a = document.createElement("a")
      a.href = url
      a.download = `${metadata.file_name}.pdf`
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
    } catch (generationError) {
      setError(isFr ? `Génération PDF impossible : ${String(generationError)}` : `PDF generation failed: ${String(generationError)}`)
    } finally {
      setIsGenerating(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
      <div className="max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-[32px] border border-slate-200 bg-white p-6 shadow-2xl sm:p-8">
        <div className="flex flex-col gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <p className="text-xs font-black uppercase tracking-[0.22em] text-blue-700">Engineering PDF</p>
            <h2 className="mt-2 text-2xl font-black tracking-tight text-slate-950">{isFr ? "Rapport PDF bureau d'études" : "Engineering-office PDF report"}</h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
              {isFr
                ? "Choisis la langue du rapport et renseigne les informations de page de garde. Les logos sont optionnels."
                : "Choose the report language and fill in cover-page information. Logos are optional."}
            </p>
          </div>
          <button type="button" onClick={close} className="rounded-2xl border border-slate-200 px-4 py-2 text-sm font-black text-slate-700 transition hover:bg-slate-50">
            {isFr ? "Fermer" : "Close"}
          </button>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <label className="space-y-1.5">
            <span className="text-[11px] font-black uppercase tracking-[0.16em] text-slate-600">{isFr ? "Langue du rapport" : "Report language"}</span>
            <select
              value={form.language}
              onChange={(event) => update("language", event.target.value)}
              className="h-11 w-full rounded-2xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-900 outline-none transition focus:border-blue-500 focus:ring-4 focus:ring-blue-100"
            >
              <option value="fr">Français</option>
              <option value="en">English</option>
            </select>
          </label>
          <Field label={isFr ? "Titre du rapport" : "Report title"} value={form.report_title} onChange={(value) => update("report_title", value)} />
          <Field label={isFr ? "Nom du projet" : "Project name"} value={form.project_name} onChange={(value) => update("project_name", value)} />
          <Field label={isFr ? "Site" : "Site"} value={form.site_name} onChange={(value) => update("site_name", value)} />
          <Field label={isFr ? "Référence affaire" : "Reference"} value={form.reference} onChange={(value) => update("reference", value)} />
          <Field label={isFr ? "Entreprise d'étude" : "Study company"} value={form.study_company} onChange={(value) => update("study_company", value)} />
          <Field label={isFr ? "Entreprise cliente" : "Client company"} value={form.client_company} onChange={(value) => update("client_company", value)} />
          <Field label={isFr ? "Préparé par" : "Prepared by"} value={form.prepared_by} onChange={(value) => update("prepared_by", value)} />
          <Field label={isFr ? "Date du rapport" : "Report date"} value={form.report_date} onChange={(value) => update("report_date", value)} />
          <Field label={isFr ? "Nom du fichier" : "File name"} value={form.file_name} onChange={(value) => update("file_name", value)} />
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <LogoInput label={isFr ? "Logo entreprise d'étude" : "Study company logo"} fileName={studyLogoName} onChange={(event) => handleLogo(event, "study")} />
          <LogoInput label={isFr ? "Logo entreprise cliente" : "Client company logo"} fileName={clientLogoName} onChange={(event) => handleLogo(event, "client")} />
        </div>

        <div className="mt-6 rounded-2xl border border-blue-100 bg-blue-50 p-4 text-sm font-semibold leading-6 text-blue-950">
          {isFr
            ? "Le PDF sépare clairement les entrées utilisateur, les preuves de calcul, le choix de section, les alternatives et les recommandations BE. Les sources internes et états moteur bruts ne sont pas imprimés."
            : "The PDF clearly separates user inputs, calculation evidence, selected section, alternatives and engineering recommendations. Internal sources and raw engine states are not printed."}
        </div>

        {error ? <div className="mt-4 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm font-bold text-red-700">{error}</div> : null}

        <div className="mt-7 flex flex-col gap-3 sm:flex-row sm:justify-end">
          <button type="button" onClick={close} className="rounded-2xl border border-slate-200 px-5 py-3 text-sm font-black text-slate-700 transition hover:bg-slate-50">
            {isFr ? "Annuler" : "Cancel"}
          </button>
          <button type="button" onClick={generate} disabled={!canGenerate} className="rounded-2xl bg-slate-950 px-5 py-3 text-sm font-black text-white shadow-lg transition hover:scale-[1.01] disabled:cursor-not-allowed disabled:bg-slate-300">
            {isGenerating ? (isFr ? "Génération en cours..." : "Generating...") : (isFr ? "Télécharger le PDF" : "Download PDF")}
          </button>
        </div>
      </div>
    </div>
  )
}

export default ExportModal
