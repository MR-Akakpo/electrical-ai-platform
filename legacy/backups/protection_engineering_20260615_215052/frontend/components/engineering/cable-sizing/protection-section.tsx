"use client"

import { useMemo, useState } from "react"
import { ValidatedNumberInput } from "@/components/engineering/cable-sizing/validated-number-input"

type CurveKey = "B" | "C" | "D" | "Z" | "K" | "MA"

type CurveData = {
  min: number
  max: number
  label: string
  application: string
}

type ProfileData = {
  label: string
  standard: string
  current: "AC" | "DC"
  referenceTemperature: string
  image: string
  thermalNote: string
  curves: Partial<Record<CurveKey, CurveData>>
}

const CURVE_PROFILES: Record<string, ProfileData> = {
  iec60898_ac: {
    label: "IEC/EN 60898-1 - AC 50/60 Hz",
    standard: "IEC/EN 60898-1",
    current: "AC",
    referenceTemperature: "30 °C",
    image: "/engineering/tripping-curves/iec60898-ac-bcd.png",
    thermalNote: "1,13 In : non-déclenchement 3600 s ; 1,45 In : déclenchement 3600 s ; 2,55 In : zone 1 à 60 s selon calibre.",
    curves: {
      B: { min: 3, max: 5, label: "3 à 5 In", application: "Faibles appels de courant, lignes longues, charges résistives." },
      C: { min: 5, max: 10, label: "5 à 10 In", application: "Distribution générale, éclairage, prises et charges mixtes." },
      D: { min: 10, max: 14, label: "10 à 14 In", application: "Appels élevés : transformateurs, moteurs et charges fortement inductives." },
    },
  },
  iec60947_ac: {
    label: "IEC/EN 60947-2 - AC industriel",
    standard: "IEC/EN 60947-2",
    current: "AC",
    referenceTemperature: "50 °C (famille iC60 de référence)",
    image: "/engineering/tripping-curves/iec60947-ac-bcd.png",
    thermalNote: "1,05 In : non-déclenchement 3600 s ; 1,30 In : déclenchement 3600 s. Seuils magnétiques avec tolérance ±20 %.",
    curves: {
      B: { min: 3.2, max: 4.8, label: "4 In ±20 %", application: "Protection industrielle à faible courant d'appel." },
      C: { min: 6.4, max: 9.6, label: "8 In ±20 %", application: "Distribution industrielle générale." },
      D: { min: 9.6, max: 14.4, label: "12 In ±20 %", application: "Transformateurs, moteurs et forts appels." },
      Z: { min: 2.4, max: 3.6, label: "3 In ±20 %", application: "Électronique et circuits sensibles." },
      K: { min: 9.6, max: 14.4, label: "12 In ±20 %", application: "Départs moteurs industriels et charges à fort appel." },
    },
  },
  iec60947_ma: {
    label: "IEC/EN 60947-2 - Courbe moteur MA",
    standard: "IEC/EN 60947-2",
    current: "AC",
    referenceTemperature: "Selon appareil",
    image: "/engineering/tripping-curves/iec60947-ac-ma.png",
    thermalNote: "Protection magnétique seule : l'absence de protection thermique impose une coordination avec un relais thermique moteur.",
    curves: {
      MA: { min: 9.6, max: 14.4, label: "12 In ±20 %", application: "Départs moteurs avec relais thermique séparé." },
    },
  },
  iec60947_dc: {
    label: "IEC/EN 60947-2 - Courant continu",
    standard: "IEC/EN 60947-2",
    current: "DC",
    referenceTemperature: "50 °C (famille iC60 de référence)",
    image: "/engineering/tripping-curves/iec60947-dc-bcd.png",
    thermalNote: "Seuils DC spécifiques ; ne pas appliquer directement les seuils AC. Vérifier aussi tension DC, nombre de pôles en série et pouvoir de coupure constructeur.",
    curves: {
      B: { min: 4.56, max: 6.84, label: "5,7 In ±20 %", application: "Circuits DC à faible appel." },
      C: { min: 9.04, max: 13.56, label: "11,3 In ±20 %", application: "Distribution DC générale." },
      D: { min: 13.6, max: 20.4, label: "17 In ±20 %", application: "Charges DC à fort appel." },
      Z: { min: 3.36, max: 5.04, label: "4,2 In ±20 %", application: "Électronique DC sensible." },
      K: { min: 13.6, max: 20.4, label: "17 In ±20 %", application: "Charges industrielles DC à fort appel." },
    },
  },
}

export function ProtectionSection({ formData, setFormData, language }: any) {
  const [openedCurve, setOpenedCurve] = useState<CurveKey | null>(null)
  const [showInrush, setShowInrush] = useState(false)

  const currentType = String(formData.current_type || "AC").toUpperCase() === "DC" ? "DC" : "AC"
  const availableProfiles = Object.entries(CURVE_PROFILES).filter(([, item]) => item.current === currentType)
  const requestedProfile = String(formData.breaker_curve_profile || (currentType === "DC" ? "iec60947_dc" : "iec60898_ac"))
  const profileKey = CURVE_PROFILES[requestedProfile]?.current === currentType
    ? requestedProfile
    : availableProfiles[0][0]
  const profile = CURVE_PROFILES[profileKey]
  const curveKeys = Object.keys(profile.curves) as CurveKey[]
  const selectedCurve = profile.curves[String(formData.breaker_curve || curveKeys[0]).toUpperCase() as CurveKey]
    ? String(formData.breaker_curve || curveKeys[0]).toUpperCase() as CurveKey
    : curveKeys[0]
  const curve = profile.curves[selectedCurve]!

  const updateField = (field: string, value: any) => setFormData({ ...formData, [field]: value })

  const analysis = useMemo(() => {
    const rated = Number(formData.protection_rated_current_a || 0)
    const faultA = Number(formData.fault_current_ka || 0) * 1000
    const duration = Number(formData.fault_duration_s || 0)
    if (!(rated > 0) || !(faultA >= 0)) return null

    const ratio = faultA / rated
    const guaranteed = ratio >= curve.max
    const possible = ratio >= curve.min
    const overTwenty = ratio > 20

    return {
      rated,
      faultA,
      duration,
      ratio,
      imMin: curve.min * rated,
      imMax: curve.max * rated,
      guaranteed,
      possible,
      overTwenty,
    }
  }, [formData.protection_rated_current_a, formData.fault_current_ka, formData.fault_duration_s, curve.min, curve.max])

  const openedData = openedCurve ? profile.curves[openedCurve] : null

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <div className="mb-4 text-sm font-black uppercase tracking-[0.18em] text-red-600">PROTECTION ENGINEERING</div>
        <h2 className="text-3xl font-black text-slate-950">
          {language === "fr" ? "Coordination des protections" : "Protection coordination"}
        </h2>
        <p className="mt-4 max-w-5xl text-sm leading-6 text-slate-600">
          {language === "fr"
            ? "Sélection de l'appareil, analyse de la courbe temps-courant, vérification du déclenchement magnétique et définition de la durée de défaut utilisée pour la tenue thermique du câble."
            : "Device selection, time-current curve analysis, magnetic-trip verification and definition of the fault duration used for cable thermal withstand."}
        </p>
      </div>

      <div className="space-y-8">
        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Appareil et référentiel</div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Type de protection demandé</label>
              <select
                value={formData.protection_type || "auto"}
                onChange={(e) => updateField("protection_type", e.target.value)}
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold outline-none focus:border-red-500"
              >
                <option value="auto">Automatique par le moteur</option>
                <option value="MCB">MCB - disjoncteur modulaire</option>
                <option value="MCCB">MCCB - boîtier moulé</option>
                <option value="ACB">ACB - disjoncteur ouvert</option>
              </select>
              <p className="text-xs leading-5 text-slate-500">La sélection automatique Ib ≤ In ≤ Iz et Icu ≥ Icc reste active. Le choix demandé est contrôlé par rapport au type retenu par le moteur.</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Norme et famille de courbes</label>
              <select
                value={profileKey}
                onChange={(e) => {
                  const nextProfile = CURVE_PROFILES[e.target.value]
                  const firstCurve = Object.keys(nextProfile.curves)[0]
                  setFormData({ ...formData, breaker_curve_profile: e.target.value, breaker_curve: firstCurve })
                }}
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold outline-none focus:border-red-500"
              >
                {availableProfiles.map(([key, item]) => <option key={key} value={key}>{item.label}</option>)}
              </select>
              <p className="text-xs leading-5 text-slate-500">Référence thermique : {profile.referenceTemperature}. Le courant {currentType} provient du Bloc 1.</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Calibre In d'étude</label>
              <ValidatedNumberInput
                label="In"
                unit="A"
                value={formData.protection_rated_current_a || 0}
                min={0}
                max={10000}
                step={1}
                field="protection_rated_current_a"
                formData={formData}
                setFormData={setFormData}
                language={language}
              />
              <p className="text-xs leading-5 text-slate-500">0 = calibre automatique du moteur. Une valeur renseignée permet une pré-analyse immédiate de Icc/In.</p>
            </div>
          </div>
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Courbes de déclenchement</div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
            {curveKeys.map((key) => {
              const item = profile.curves[key]!
              const active = key === selectedCurve
              return (
                <button
                  type="button"
                  key={key}
                  onClick={() => { updateField("breaker_curve", key); setOpenedCurve(key) }}
                  className={`rounded-2xl border p-4 text-left transition ${active ? "border-red-500 bg-red-50 shadow-sm" : "border-slate-200 hover:border-red-300 hover:bg-slate-50"}`}
                >
                  <div className="text-2xl font-black text-slate-950">{key}</div>
                  <div className="mt-1 text-xs font-bold text-red-600">{item.label}</div>
                  <div className="mt-2 text-xs leading-5 text-slate-500">Cliquer pour afficher la courbe constructeur.</div>
                </button>
              )
            })}
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button type="button" onClick={() => setOpenedCurve(selectedCurve)} className="rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm font-bold text-red-700 hover:bg-red-100">
              Ouvrir la courbe {selectedCurve}
            </button>
            {["B", "C", "D"].includes(selectedCurve) && currentType === "AC" && (
              <button type="button" onClick={() => setShowInrush(true)} className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50">
                Coordination avec courant d'appel
              </button>
            )}
          </div>
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Défaut et tenue thermique</div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Courant de court-circuit présumé</label>
              <ValidatedNumberInput label="Icc" unit="kA" value={formData.fault_current_ka} min={0} max={200} step={0.1} field="fault_current_ka" formData={formData} setFormData={setFormData} language={language} />
              <p className="text-xs leading-5 text-slate-500">Utilisé pour le pouvoir de coupure, la tenue thermique et l'analyse du seuil magnétique.</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Durée de défaut de calcul</label>
              <ValidatedNumberInput label="t" unit="s" value={formData.fault_duration_s} min={0.001} max={10} step={0.001} field="fault_duration_s" formData={formData} setFormData={setFormData} language={language} />
              <p className="text-xs leading-5 text-slate-500">Cette valeur reste celle utilisée par le moteur pour la contrainte thermique adiabatique du câble. Elle n'est pas remplacée automatiquement par une lecture approximative de courbe.</p>
            </div>
          </div>
        </section>

        <section>
          <div className="mb-4 flex items-center gap-3">
            <div className="text-xs font-black uppercase tracking-[0.22em] text-red-600">Analyse d'ingénierie</div>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Courbe sélectionnée</div>
              <div className="mt-2 text-xl font-black text-slate-950">{selectedCurve} - {curve.label}</div>
              <div className="mt-2 text-xs leading-5 text-slate-600">{curve.application}</div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Seuil magnétique</div>
              <div className="mt-2 text-xl font-black text-slate-950">{curve.min} à {curve.max} × In</div>
              <div className="mt-2 text-xs leading-5 text-slate-600">Au-dessus de la borne haute, le déclenchement magnétique est considéré garanti pour cette famille de courbe.</div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Icc / In</div>
              <div className="mt-2 text-xl font-black text-slate-950">{analysis ? analysis.ratio.toFixed(2) : "En attente de In"}</div>
              <div className="mt-2 text-xs leading-5 text-slate-600">{analysis ? `Im : ${analysis.imMin.toFixed(0)} à ${analysis.imMax.toFixed(0)} A` : "Le calibre final sera fourni par le moteur de calcul."}</div>
            </div>

            <div className={`rounded-2xl border p-4 ${analysis?.guaranteed ? "border-emerald-200 bg-emerald-50" : analysis?.possible ? "border-amber-200 bg-amber-50" : "border-slate-200 bg-slate-50"}`}>
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Diagnostic</div>
              <div className="mt-2 text-lg font-black text-slate-950">
                {!analysis ? "Analyse après calcul" : analysis.guaranteed ? "Magnétique garanti" : analysis.possible ? "Zone de tolérance" : "Magnétique non garanti"}
              </div>
              <div className="mt-2 text-xs leading-5 text-slate-600">
                {analysis?.overTwenty
                  ? "Icc > 20 In : utiliser les données constructeur I²t et limitation pour le temps total et la sélectivité."
                  : analysis?.guaranteed
                    ? "La zone magnétique constructeur est dépassée. La durée saisie reste la valeur de calcul thermique."
                    : "Vérifier la courbe temps-courant complète, le défaut minimal et le réglage réel de l'appareil."}
              </div>
            </div>
          </div>

          <div className="mt-4 rounded-2xl border border-red-100 bg-red-50/60 p-4 text-xs leading-6 text-slate-700">
            <strong>Limite d'utilisation :</strong> la courbe temps-courant permet l'analyse surcharge/magnétique. Pour les forts courts-circuits, la sélectivité et la tenue finale, utiliser les tableaux constructeur de discrimination, limitation et I²t. Le module Arc Flash reste traité séparément.
          </div>
        </section>
      </div>

      {openedCurve && openedData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4" onClick={() => setOpenedCurve(null)}>
          <div className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">{profile.standard}</div>
                <h3 className="mt-2 text-2xl font-black text-slate-950">Courbe {openedCurve} - {openedData.label}</h3>
                <p className="mt-2 text-sm text-slate-600">{openedData.application}</p>
              </div>
              <button type="button" onClick={() => setOpenedCurve(null)} className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold">Fermer</button>
            </div>
            <img src={profile.image} alt={`Courbes constructeur ${profile.standard} - sélection ${openedCurve}`} className="mt-6 w-full rounded-2xl border border-slate-200 bg-white object-contain" />
            {["Z", "K"].includes(openedCurve) && profileKey === "iec60947_ac" && (
              <img src="/engineering/tripping-curves/iec60947-ac-zk.png" alt="Courbes Z et K IEC 60947-2" className="mt-4 w-full rounded-2xl border border-slate-200 bg-white object-contain" />
            )}
            {["Z", "K"].includes(openedCurve) && profileKey === "iec60947_dc" && (
              <img src="/engineering/tripping-curves/iec60947-dc-zk.png" alt="Courbes Z et K DC IEC 60947-2" className="mt-4 w-full rounded-2xl border border-slate-200 bg-white object-contain" />
            )}
            <div className="mt-5 grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl bg-slate-50 p-4"><div className="text-xs font-bold text-slate-500">Seuil</div><div className="mt-1 font-black">{openedData.min} à {openedData.max} × In</div></div>
              <div className="rounded-2xl bg-slate-50 p-4"><div className="text-xs font-bold text-slate-500">Température de référence</div><div className="mt-1 font-black">{profile.referenceTemperature}</div></div>
              <div className="rounded-2xl bg-slate-50 p-4"><div className="text-xs font-bold text-slate-500">Source</div><div className="mt-1 font-black">Schneider Electric CA908024E</div></div>
            </div>
            <p className="mt-4 rounded-2xl border border-slate-200 p-4 text-sm leading-6 text-slate-700">{profile.thermalNote}</p>
          </div>
        </div>
      )}

      {showInrush && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4" onClick={() => setShowInrush(false)}>
          <div className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-start justify-between gap-4">
              <div><div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">Coordination avec les charges</div><h3 className="mt-2 text-2xl font-black">Courant d'appel Ipeak / In</h3></div>
              <button type="button" onClick={() => setShowInrush(false)} className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold">Fermer</button>
            </div>
            <img src="/engineering/tripping-curves/coordination-inrush-bcd.png" alt="Coordination B C D avec courant d'appel" className="mt-6 w-full rounded-2xl border border-slate-200 object-contain" />
            <p className="mt-4 text-sm leading-6 text-slate-700">Cette courbe complète l'analyse des pointes très brèves. Elle sert à réduire le risque de déclenchement intempestif, mais ne remplace pas le calcul du court-circuit minimal ni les données constructeur du produit retenu.</p>
          </div>
        </div>
      )}
    </div>
  )
}
