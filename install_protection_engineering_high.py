from __future__ import annotations

from pathlib import Path
from datetime import datetime
import json
import re
import shutil
import subprocess
import sys
import urllib.request

ROOT = Path.cwd()
FRONTEND = ROOT / "frontend"
BACKEND = ROOT / "backend"

if not FRONTEND.exists() or not BACKEND.exists():
    raise SystemExit("PROJECT_ROOT_NOT_FOUND: execute from electrical-ai-platform root")

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_root = ROOT / "backups" / f"protection_engineering_{stamp}"
backup_root.mkdir(parents=True, exist_ok=True)


def backup(path: Path) -> None:
    rel = path.relative_to(ROOT)
    dst = backup_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dst)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def find_reference_pdf() -> Path:
    search_roots = [
        ROOT,
        Path.home() / "Downloads",
        Path.home() / "Documents",
        Path.home() / "Desktop",
    ]
    for base in search_roots:
        if not base.exists():
            continue
        try:
            for candidate in base.rglob("CA908024E*.pdf"):
                if candidate.is_file():
                    return candidate
        except (PermissionError, OSError):
            continue

    target = ROOT / "docs" / "references" / "CA908024E_tripping_curves.pdf"
    target.parent.mkdir(parents=True, exist_ok=True)
    official_url = "https://ckm-content.se.com/ckmContent/sfc/servlet.shepherd/document/download/0691H00000F9sX6QAJ"
    print("REFERENCE_PDF_NOT_FOUND_LOCALLY: downloading official Schneider document...")
    urllib.request.urlretrieve(official_url, target)
    return target


def ensure_pymupdf():
    try:
        import fitz  # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pymupdf"])


def extract_curve_assets(pdf_path: Path) -> None:
    ensure_pymupdf()
    import fitz

    asset_dir = FRONTEND / "public" / "engineering" / "tripping-curves"
    asset_dir.mkdir(parents=True, exist_ok=True)

    pdf = fitz.open(pdf_path)
    # Coordinates are PDF points on A4 pages. The selected areas are manufacturer charts,
    # not reconstructed or approximated drawings.
    clips = {
        "iec60898-ac-bcd.png": (1, (305, 155, 560, 450)),
        "iec60947-ac-bcd.png": (4, (35, 475, 290, 770)),
        "iec60947-ac-zk.png": (4, (300, 475, 565, 770)),
        "iec60947-ac-ma.png": (6, (35, 145, 300, 520)),
        "iec60947-dc-bcd.png": (7, (35, 475, 290, 770)),
        "iec60947-dc-zk.png": (7, (300, 475, 565, 770)),
        "coordination-inrush-bcd.png": (9, (250, 205, 560, 420)),
    }

    for filename, (page_index, rect_values) in clips.items():
        if page_index >= len(pdf):
            raise RuntimeError(f"REFERENCE_PDF_PAGE_MISSING: {page_index + 1}")
        page = pdf[page_index]
        clip = fitz.Rect(*rect_values)
        pix = page.get_pixmap(matrix=fitz.Matrix(3, 3), clip=clip, alpha=False)
        pix.save(asset_dir / filename)

    metadata = {
        "source": "Schneider Electric CA908024E - Tripping curves",
        "reference_pdf": str(pdf_path),
        "assets": list(clips.keys()),
        "engineering_notice": (
            "Time-current curves are used for thermal/magnetic zone analysis. "
            "For high short-circuit currents and final selectivity, manufacturer I2t, "
            "current-limiting and discrimination tables remain required."
        ),
    }
    write(asset_dir / "source.json", json.dumps(metadata, indent=2, ensure_ascii=False))
    print("TRIPPING_CURVE_ASSETS_EXTRACTED_OK:", asset_dir)


def detect_protection_component() -> Path:
    candidates = []
    for p in (FRONTEND / "components" / "engineering" / "cable-sizing").glob("*.tsx"):
        text = read(p)
        if "Coordination des protections" in text or "PROTECTION ENGINEERING" in text:
            candidates.append(p)
    if len(candidates) != 1:
        raise SystemExit(f"PROTECTION_COMPONENT_DETECTION_FAILED: {candidates}")
    return candidates[0]


def rebuild_protection_component(component: Path) -> None:
    original = read(component)
    match = re.search(r"export\s+(default\s+)?function\s+([A-Za-z_][A-Za-z0-9_]*)", original)
    if not match:
        raise SystemExit("PROTECTION_EXPORT_FUNCTION_NOT_FOUND")
    is_default = bool(match.group(1))
    component_name = match.group(2)
    export_decl = "export default function" if is_default else "export function"
    backup(component)

    content = f'''"use client"

import {{ useMemo, useState }} from "react"
import {{ ValidatedNumberInput }} from "@/components/engineering/cable-sizing/validated-number-input"

type CurveKey = "B" | "C" | "D" | "Z" | "K" | "MA"

type CurveData = {{
  min: number
  max: number
  label: string
  application: string
}}

type ProfileData = {{
  label: string
  standard: string
  current: "AC" | "DC"
  referenceTemperature: string
  image: string
  thermalNote: string
  curves: Partial<Record<CurveKey, CurveData>>
}}

const CURVE_PROFILES: Record<string, ProfileData> = {{
  iec60898_ac: {{
    label: "IEC/EN 60898-1 - AC 50/60 Hz",
    standard: "IEC/EN 60898-1",
    current: "AC",
    referenceTemperature: "30 °C",
    image: "/engineering/tripping-curves/iec60898-ac-bcd.png",
    thermalNote: "1,13 In : non-déclenchement 3600 s ; 1,45 In : déclenchement 3600 s ; 2,55 In : zone 1 à 60 s selon calibre.",
    curves: {{
      B: {{ min: 3, max: 5, label: "3 à 5 In", application: "Faibles appels de courant, lignes longues, charges résistives." }},
      C: {{ min: 5, max: 10, label: "5 à 10 In", application: "Distribution générale, éclairage, prises et charges mixtes." }},
      D: {{ min: 10, max: 14, label: "10 à 14 In", application: "Appels élevés : transformateurs, moteurs et charges fortement inductives." }},
    }},
  }},
  iec60947_ac: {{
    label: "IEC/EN 60947-2 - AC industriel",
    standard: "IEC/EN 60947-2",
    current: "AC",
    referenceTemperature: "50 °C (famille iC60 de référence)",
    image: "/engineering/tripping-curves/iec60947-ac-bcd.png",
    thermalNote: "1,05 In : non-déclenchement 3600 s ; 1,30 In : déclenchement 3600 s. Seuils magnétiques avec tolérance ±20 %.",
    curves: {{
      B: {{ min: 3.2, max: 4.8, label: "4 In ±20 %", application: "Protection industrielle à faible courant d'appel." }},
      C: {{ min: 6.4, max: 9.6, label: "8 In ±20 %", application: "Distribution industrielle générale." }},
      D: {{ min: 9.6, max: 14.4, label: "12 In ±20 %", application: "Transformateurs, moteurs et forts appels." }},
      Z: {{ min: 2.4, max: 3.6, label: "3 In ±20 %", application: "Électronique et circuits sensibles." }},
      K: {{ min: 9.6, max: 14.4, label: "12 In ±20 %", application: "Départs moteurs industriels et charges à fort appel." }},
    }},
  }},
  iec60947_ma: {{
    label: "IEC/EN 60947-2 - Courbe moteur MA",
    standard: "IEC/EN 60947-2",
    current: "AC",
    referenceTemperature: "Selon appareil",
    image: "/engineering/tripping-curves/iec60947-ac-ma.png",
    thermalNote: "Protection magnétique seule : l'absence de protection thermique impose une coordination avec un relais thermique moteur.",
    curves: {{
      MA: {{ min: 9.6, max: 14.4, label: "12 In ±20 %", application: "Départs moteurs avec relais thermique séparé." }},
    }},
  }},
  iec60947_dc: {{
    label: "IEC/EN 60947-2 - Courant continu",
    standard: "IEC/EN 60947-2",
    current: "DC",
    referenceTemperature: "50 °C (famille iC60 de référence)",
    image: "/engineering/tripping-curves/iec60947-dc-bcd.png",
    thermalNote: "Seuils DC spécifiques ; ne pas appliquer directement les seuils AC. Vérifier aussi tension DC, nombre de pôles en série et pouvoir de coupure constructeur.",
    curves: {{
      B: {{ min: 4.56, max: 6.84, label: "5,7 In ±20 %", application: "Circuits DC à faible appel." }},
      C: {{ min: 9.04, max: 13.56, label: "11,3 In ±20 %", application: "Distribution DC générale." }},
      D: {{ min: 13.6, max: 20.4, label: "17 In ±20 %", application: "Charges DC à fort appel." }},
      Z: {{ min: 3.36, max: 5.04, label: "4,2 In ±20 %", application: "Électronique DC sensible." }},
      K: {{ min: 13.6, max: 20.4, label: "17 In ±20 %", application: "Charges industrielles DC à fort appel." }},
    }},
  }},
}}

{export_decl} {component_name}({{ formData, setFormData, language }}: any) {{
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

  const updateField = (field: string, value: any) => setFormData({{ ...formData, [field]: value }})

  const analysis = useMemo(() => {{
    const rated = Number(formData.protection_rated_current_a || 0)
    const faultA = Number(formData.fault_current_ka || 0) * 1000
    const duration = Number(formData.fault_duration_s || 0)
    if (!(rated > 0) || !(faultA >= 0)) return null

    const ratio = faultA / rated
    const guaranteed = ratio >= curve.max
    const possible = ratio >= curve.min
    const overTwenty = ratio > 20

    return {{
      rated,
      faultA,
      duration,
      ratio,
      imMin: curve.min * rated,
      imMax: curve.max * rated,
      guaranteed,
      possible,
      overTwenty,
    }}
  }}, [formData.protection_rated_current_a, formData.fault_current_ka, formData.fault_duration_s, curve.min, curve.max])

  const openedData = openedCurve ? profile.curves[openedCurve] : null

  return (
    <div className="rounded-[32px] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-8">
        <div className="mb-4 text-sm font-black uppercase tracking-[0.18em] text-red-600">PROTECTION ENGINEERING</div>
        <h2 className="text-3xl font-black text-slate-950">
          {{language === "fr" ? "Coordination des protections" : "Protection coordination"}}
        </h2>
        <p className="mt-4 max-w-5xl text-sm leading-6 text-slate-600">
          {{language === "fr"
            ? "Sélection de l'appareil, analyse de la courbe temps-courant, vérification du déclenchement magnétique et définition de la durée de défaut utilisée pour la tenue thermique du câble."
            : "Device selection, time-current curve analysis, magnetic-trip verification and definition of the fault duration used for cable thermal withstand."}}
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
                value={{formData.protection_type || "auto"}}
                onChange={{(e) => updateField("protection_type", e.target.value)}}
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
                value={{profileKey}}
                onChange={{(e) => {{
                  const nextProfile = CURVE_PROFILES[e.target.value]
                  const firstCurve = Object.keys(nextProfile.curves)[0]
                  setFormData({{ ...formData, breaker_curve_profile: e.target.value, breaker_curve: firstCurve }})
                }}}}
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold outline-none focus:border-red-500"
              >
                {{availableProfiles.map(([key, item]) => <option key={{key}} value={{key}}>{{item.label}}</option>)}}
              </select>
              <p className="text-xs leading-5 text-slate-500">Référence thermique : {{profile.referenceTemperature}}. Le courant {{currentType}} provient du Bloc 1.</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Calibre In d'étude</label>
              <ValidatedNumberInput
                label="In"
                unit="A"
                value={{formData.protection_rated_current_a || 0}}
                min={{0}}
                max={{10000}}
                step={{1}}
                field="protection_rated_current_a"
                formData={{formData}}
                setFormData={{setFormData}}
                language={{language}}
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
            {{curveKeys.map((key) => {{
              const item = profile.curves[key]!
              const active = key === selectedCurve
              return (
                <button
                  type="button"
                  key={{key}}
                  onClick={{() => {{ updateField("breaker_curve", key); setOpenedCurve(key) }}}}
                  className={{`rounded-2xl border p-4 text-left transition ${{active ? "border-red-500 bg-red-50 shadow-sm" : "border-slate-200 hover:border-red-300 hover:bg-slate-50"}}`}}
                >
                  <div className="text-2xl font-black text-slate-950">{{key}}</div>
                  <div className="mt-1 text-xs font-bold text-red-600">{{item.label}}</div>
                  <div className="mt-2 text-xs leading-5 text-slate-500">Cliquer pour afficher la courbe constructeur.</div>
                </button>
              )
            }})}}
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-3">
            <button type="button" onClick={{() => setOpenedCurve(selectedCurve)}} className="rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm font-bold text-red-700 hover:bg-red-100">
              Ouvrir la courbe {{selectedCurve}}
            </button>
            {{["B", "C", "D"].includes(selectedCurve) && currentType === "AC" && (
              <button type="button" onClick={{() => setShowInrush(true)}} className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50">
                Coordination avec courant d'appel
              </button>
            )}}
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
              <ValidatedNumberInput label="Icc" unit="kA" value={{formData.fault_current_ka}} min={{0}} max={{200}} step={{0.1}} field="fault_current_ka" formData={{formData}} setFormData={{setFormData}} language={{language}} />
              <p className="text-xs leading-5 text-slate-500">Utilisé pour le pouvoir de coupure, la tenue thermique et l'analyse du seuil magnétique.</p>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-bold text-slate-700">Durée de défaut de calcul</label>
              <ValidatedNumberInput label="t" unit="s" value={{formData.fault_duration_s}} min={{0.001}} max={{10}} step={{0.001}} field="fault_duration_s" formData={{formData}} setFormData={{setFormData}} language={{language}} />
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
              <div className="mt-2 text-xl font-black text-slate-950">{{selectedCurve}} - {{curve.label}}</div>
              <div className="mt-2 text-xs leading-5 text-slate-600">{{curve.application}}</div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Seuil magnétique</div>
              <div className="mt-2 text-xl font-black text-slate-950">{{curve.min}} à {{curve.max}} × In</div>
              <div className="mt-2 text-xs leading-5 text-slate-600">Au-dessus de la borne haute, le déclenchement magnétique est considéré garanti pour cette famille de courbe.</div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Icc / In</div>
              <div className="mt-2 text-xl font-black text-slate-950">{{analysis ? analysis.ratio.toFixed(2) : "En attente de In"}}</div>
              <div className="mt-2 text-xs leading-5 text-slate-600">{{analysis ? `Im : ${{analysis.imMin.toFixed(0)}} à ${{analysis.imMax.toFixed(0)}} A` : "Le calibre final sera fourni par le moteur de calcul."}}</div>
            </div>

            <div className={{`rounded-2xl border p-4 ${{analysis?.guaranteed ? "border-emerald-200 bg-emerald-50" : analysis?.possible ? "border-amber-200 bg-amber-50" : "border-slate-200 bg-slate-50"}}`}}>
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500">Diagnostic</div>
              <div className="mt-2 text-lg font-black text-slate-950">
                {{!analysis ? "Analyse après calcul" : analysis.guaranteed ? "Magnétique garanti" : analysis.possible ? "Zone de tolérance" : "Magnétique non garanti"}}
              </div>
              <div className="mt-2 text-xs leading-5 text-slate-600">
                {{analysis?.overTwenty
                  ? "Icc > 20 In : utiliser les données constructeur I²t et limitation pour le temps total et la sélectivité."
                  : analysis?.guaranteed
                    ? "La zone magnétique constructeur est dépassée. La durée saisie reste la valeur de calcul thermique."
                    : "Vérifier la courbe temps-courant complète, le défaut minimal et le réglage réel de l'appareil."}}
              </div>
            </div>
          </div>

          <div className="mt-4 rounded-2xl border border-red-100 bg-red-50/60 p-4 text-xs leading-6 text-slate-700">
            <strong>Limite d'utilisation :</strong> la courbe temps-courant permet l'analyse surcharge/magnétique. Pour les forts courts-circuits, la sélectivité et la tenue finale, utiliser les tableaux constructeur de discrimination, limitation et I²t. Le module Arc Flash reste traité séparément.
          </div>
        </section>
      </div>

      {{openedCurve && openedData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4" onClick={{() => setOpenedCurve(null)}}>
          <div className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl" onClick={{(e) => e.stopPropagation()}}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">{{profile.standard}}</div>
                <h3 className="mt-2 text-2xl font-black text-slate-950">Courbe {{openedCurve}} - {{openedData.label}}</h3>
                <p className="mt-2 text-sm text-slate-600">{{openedData.application}}</p>
              </div>
              <button type="button" onClick={{() => setOpenedCurve(null)}} className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold">Fermer</button>
            </div>
            <img src={{profile.image}} alt={{`Courbes constructeur ${{profile.standard}} - sélection ${{openedCurve}}`}} className="mt-6 w-full rounded-2xl border border-slate-200 bg-white object-contain" />
            {{["Z", "K"].includes(openedCurve) && profileKey === "iec60947_ac" && (
              <img src="/engineering/tripping-curves/iec60947-ac-zk.png" alt="Courbes Z et K IEC 60947-2" className="mt-4 w-full rounded-2xl border border-slate-200 bg-white object-contain" />
            )}}
            {{["Z", "K"].includes(openedCurve) && profileKey === "iec60947_dc" && (
              <img src="/engineering/tripping-curves/iec60947-dc-zk.png" alt="Courbes Z et K DC IEC 60947-2" className="mt-4 w-full rounded-2xl border border-slate-200 bg-white object-contain" />
            )}}
            <div className="mt-5 grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl bg-slate-50 p-4"><div className="text-xs font-bold text-slate-500">Seuil</div><div className="mt-1 font-black">{{openedData.min}} à {{openedData.max}} × In</div></div>
              <div className="rounded-2xl bg-slate-50 p-4"><div className="text-xs font-bold text-slate-500">Température de référence</div><div className="mt-1 font-black">{{profile.referenceTemperature}}</div></div>
              <div className="rounded-2xl bg-slate-50 p-4"><div className="text-xs font-bold text-slate-500">Source</div><div className="mt-1 font-black">Schneider Electric CA908024E</div></div>
            </div>
            <p className="mt-4 rounded-2xl border border-slate-200 p-4 text-sm leading-6 text-slate-700">{{profile.thermalNote}}</p>
          </div>
        </div>
      )}}

      {{showInrush && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4" onClick={{() => setShowInrush(false)}}>
          <div className="max-h-[92vh] w-full max-w-5xl overflow-auto rounded-3xl bg-white p-6 shadow-2xl" onClick={{(e) => e.stopPropagation()}}>
            <div className="flex items-start justify-between gap-4">
              <div><div className="text-xs font-black uppercase tracking-[0.2em] text-red-600">Coordination avec les charges</div><h3 className="mt-2 text-2xl font-black">Courant d'appel Ipeak / In</h3></div>
              <button type="button" onClick={{() => setShowInrush(false)}} className="rounded-xl border border-slate-200 px-3 py-2 text-sm font-bold">Fermer</button>
            </div>
            <img src="/engineering/tripping-curves/coordination-inrush-bcd.png" alt="Coordination B C D avec courant d'appel" className="mt-6 w-full rounded-2xl border border-slate-200 object-contain" />
            <p className="mt-4 text-sm leading-6 text-slate-700">Cette courbe complète l'analyse des pointes très brèves. Elle sert à réduire le risque de déclenchement intempestif, mais ne remplace pas le calcul du court-circuit minimal ni les données constructeur du produit retenu.</p>
          </div>
        </div>
      )}}
    </div>
  )
}}
'''
    write(component, content)
    print("PROTECTION_COMPONENT_REBUILT_OK:", component)


def patch_frontend_form() -> None:
    form = FRONTEND / "components" / "engineering" / "forms" / "premium-cable-sizing-form.tsx"
    if not form.exists():
        raise SystemExit("PREMIUM_FORM_NOT_FOUND")
    backup(form)
    text = read(form)

    defaults = [
        ('breaker_curve_profile', '"iec60898_ac"'),
        ('breaker_curve', '"C"'),
        ('protection_rated_current_a', '0'),
        ('protection_type', '"auto"'),
    ]
    for key, value in defaults:
        if re.search(rf"\b{re.escape(key)}\s*:", text):
            continue
        m = re.search(r"(^\s*fault_duration_s\s*:\s*[^,]+,\s*$)", text, flags=re.M)
        if not m:
            raise SystemExit(f"FORM_DEFAULT_INSERTION_POINT_NOT_FOUND_FOR_{key}")
        text = text[:m.end()] + f"\n    {key}: {value}," + text[m.end():]

    payload_lines = {
        "breaker_curve_profile": "formData.breaker_curve_profile || (formData.current_type === \"DC\" ? \"iec60947_dc\" : \"iec60898_ac\")",
        "breaker_curve": "formData.breaker_curve || \"C\"",
        "protection_rated_current_a": "Number(formData.protection_rated_current_a || 0) > 0 ? Number(formData.protection_rated_current_a) : null",
        "protection_type_request": "formData.protection_type || \"auto\"",
    }
    for key, value in payload_lines.items():
        if re.search(rf"\b{re.escape(key)}\s*:\s*formData\.", text):
            continue
        m = re.search(r"(^\s*fault_duration_s\s*:\s*formData\.fault_duration_s\s*,\s*$)", text, flags=re.M)
        if not m:
            raise SystemExit(f"FORM_PAYLOAD_INSERTION_POINT_NOT_FOUND_FOR_{key}")
        text = text[:m.end()] + f"\n      {key}: {value}," + text[m.end():]

    write(form, text)
    print("FRONTEND_FORM_SYNC_OK")


def patch_schema() -> None:
    schema = BACKEND / "app" / "schemas" / "premium_cable_sizing_schema.py"
    if not schema.exists():
        raise SystemExit("PREMIUM_SCHEMA_NOT_FOUND")
    backup(schema)
    text = read(schema)
    fields = [
        'breaker_curve_profile: str = Field(default="iec60898_ac")',
        'breaker_curve: str = Field(default="C")',
        'protection_rated_current_a: float | None = Field(default=None, gt=0)',
        'protection_type_request: str = Field(default="auto")',
    ]
    for field in fields:
        name = field.split(":", 1)[0]
        if re.search(rf"^\s*{re.escape(name)}\s*:", text, flags=re.M):
            continue
        m = re.search(r"(^\s*fault_duration_s\s*:[^\n]+$)", text, flags=re.M)
        if not m:
            raise SystemExit(f"SCHEMA_INSERTION_POINT_NOT_FOUND_FOR_{name}")
        indent = re.match(r"\s*", m.group(1)).group(0)
        text = text[:m.end()] + "\n" + indent + field + text[m.end():]
    write(schema, text)
    print("BACKEND_SCHEMA_SYNC_OK")


def patch_engine() -> None:
    engine = BACKEND / "app" / "engineering" / "cable_sizing_premium" / "cable_sizing_premium_engine.py"
    if not engine.exists():
        raise SystemExit("PREMIUM_ENGINE_NOT_FOUND")
    backup(engine)
    text = read(engine)

    helper = r'''

# =========================================================
# SCHNEIDER / IEC TRIPPING-CURVE ENGINEERING
# Additive analysis only: it does not replace manufacturer I2t,
# limitation or discrimination tables and does not silently alter
# the cable thermal fault duration entered by the engineer.
# =========================================================
TRIPPING_CURVE_PROFILES = {
    "iec60898_ac": {
        "standard": "IEC/EN 60898-1",
        "current_type": "AC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": True,
        "curves": {"B": (3.0, 5.0), "C": (5.0, 10.0), "D": (10.0, 14.0)},
    },
    "iec60947_ac": {
        "standard": "IEC/EN 60947-2",
        "current_type": "AC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": True,
        "curves": {
            "B": (3.2, 4.8), "C": (6.4, 9.6), "D": (9.6, 14.4),
            "Z": (2.4, 3.6), "K": (9.6, 14.4),
        },
    },
    "iec60947_ma": {
        "standard": "IEC/EN 60947-2",
        "current_type": "AC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": False,
        "curves": {"MA": (9.6, 14.4)},
    },
    "iec60947_dc": {
        "standard": "IEC/EN 60947-2",
        "current_type": "DC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": True,
        "curves": {
            "B": (4.56, 6.84), "C": (9.04, 13.56), "D": (13.6, 20.4),
            "Z": (3.36, 5.04), "K": (13.6, 20.4),
        },
    },
}


def analyze_tripping_curve(
    breaker_curve_profile,
    breaker_curve,
    rated_current_a,
    fault_current_ka,
    design_fault_duration_s,
    current_type="AC",
):
    requested_profile = str(breaker_curve_profile or "").strip().lower()
    expected_current = str(current_type or "AC").strip().upper()

    profile = TRIPPING_CURVE_PROFILES.get(requested_profile)
    if profile is None or profile["current_type"] != expected_current:
        requested_profile = "iec60947_dc" if expected_current == "DC" else "iec60898_ac"
        profile = TRIPPING_CURVE_PROFILES[requested_profile]

    curve_key = str(breaker_curve or "C").strip().upper()
    if curve_key not in profile["curves"]:
        curve_key = next(iter(profile["curves"]))

    multiple_min, multiple_max = profile["curves"][curve_key]
    rated = float(rated_current_a or 0)
    fault_a = float(fault_current_ka or 0) * 1000.0
    design_duration = float(design_fault_duration_s or 0)

    result = {
        "profile": requested_profile,
        "standard": profile["standard"],
        "current_type": profile["current_type"],
        "curve": curve_key,
        "multiple_min": multiple_min,
        "multiple_max": multiple_max,
        "instantaneous_reference_max_s": profile["instantaneous_max_s"],
        "thermal_overload_protection": profile["thermal_overload_protection"],
        "design_fault_duration_s": design_duration,
        "manufacturer_data_required_for_final_validation": True,
    }

    if rated <= 0:
        result.update({
            "status": "WAITING_FOR_RATED_CURRENT",
            "magnetic_possible": None,
            "magnetic_guaranteed": None,
        })
        return result

    ratio = fault_a / rated
    possible = ratio >= multiple_min
    guaranteed = ratio >= multiple_max
    above_tcc_precision_range = ratio > 20.0

    if guaranteed:
        status = "MAGNETIC_TRIP_GUARANTEED"
    elif possible:
        status = "MAGNETIC_TOLERANCE_ZONE"
    else:
        status = "MAGNETIC_TRIP_NOT_GUARANTEED"

    if above_tcc_precision_range:
        duration_assessment = "USE_I2T_AND_CURRENT_LIMITING_DATA"
    elif guaranteed and design_duration >= profile["instantaneous_max_s"]:
        duration_assessment = "DESIGN_DURATION_CONSERVATIVE_VS_MAGNETIC_REFERENCE"
    elif guaranteed:
        duration_assessment = "DURATION_BELOW_REFERENCE_REQUIRES_MANUFACTURER_CONFIRMATION"
    else:
        duration_assessment = "FULL_TIME_CURRENT_CURVE_CHECK_REQUIRED"

    result.update({
        "rated_current_a": round(rated, 3),
        "fault_current_a": round(fault_a, 3),
        "fault_current_multiple_in": round(ratio, 3),
        "magnetic_threshold_min_a": round(multiple_min * rated, 3),
        "magnetic_threshold_max_a": round(multiple_max * rated, 3),
        "magnetic_possible": possible,
        "magnetic_guaranteed": guaranteed,
        "above_20_in": above_tcc_precision_range,
        "status": status,
        "duration_assessment": duration_assessment,
    })
    return result
'''

    if "TRIPPING_CURVE_PROFILES =" not in text:
        marker = "def select_protection_device("
        pos = text.find(marker)
        if pos < 0:
            raise SystemExit("ENGINE_SELECT_PROTECTION_MARKER_NOT_FOUND")
        text = text[:pos] + helper + "\n\n" + text[pos:]

    # Add optional parameters to the main engine signature without changing existing callers.
    if "breaker_curve_profile=" not in text:
        old = '    fault_duration_s=1,\n    earthing_system="TN-S",'
        new = (
            '    fault_duration_s=1,\n'
            '    breaker_curve_profile="iec60898_ac",\n'
            '    breaker_curve="C",\n'
            '    protection_rated_current_a=None,\n'
            '    protection_type_request="auto",\n'
            '    earthing_system="TN-S",'
        )
        if old not in text:
            raise SystemExit("ENGINE_SIGNATURE_INSERTION_POINT_NOT_FOUND")
        text = text.replace(old, new, 1)

    if "curve_analysis = analyze_tripping_curve(" not in text:
        pattern = re.compile(
            r"(\s+protection\s*=\s*select_protection_device\([\s\S]*?\n\s*\)\n)(\s+effective_fault_duration_s\s*=)",
            flags=re.M,
        )
        match = pattern.search(text)
        if not match:
            raise SystemExit("ENGINE_PROTECTION_CALL_BLOCK_NOT_FOUND")
        indent = re.match(r"\s*", match.group(2)).group(0)
        insertion = f'''{match.group(1)}
{indent}curve_analysis_current_a = protection_rated_current_a or protection.get("rated_current_a")
{indent}curve_analysis = analyze_tripping_curve(
{indent}    breaker_curve_profile=breaker_curve_profile,
{indent}    breaker_curve=breaker_curve,
{indent}    rated_current_a=curve_analysis_current_a,
{indent}    fault_current_ka=thermal_fault_current_ka,
{indent}    design_fault_duration_s=fault_duration_s,
{indent}    current_type=current_type,
{indent})
{indent}requested_type = str(protection_type_request or "auto").upper()
{indent}protection["requested_protection_type"] = requested_type
{indent}protection["requested_type_matches_auto"] = (
{indent}    True if requested_type in ["", "AUTO"]
{indent}    else requested_type == str(protection.get("protection_type") or "").upper()
{indent})
{indent}protection["curve_analysis"] = curve_analysis
{match.group(2)}'''
        text = text[:match.start()] + insertion + text[match.end():]

    # Trace the new inputs in the result payload.
    if '"breaker_curve_profile": breaker_curve_profile' not in text:
        pattern = re.compile(r'("fault_duration_s": fault_duration_s,\n)(\s*"earthing_system")')
        match = pattern.search(text)
        if not match:
            raise SystemExit("ENGINE_INPUT_TRACE_INSERTION_POINT_NOT_FOUND")
        insert = (
            match.group(1)
            + '            "breaker_curve_profile": breaker_curve_profile,\n'
            + '            "breaker_curve": breaker_curve,\n'
            + '            "protection_rated_current_a": protection_rated_current_a,\n'
            + '            "protection_type_request": protection_type_request,\n'
            + match.group(2)
        )
        text = text[:match.start()] + insert + text[match.end():]

    write(engine, text)
    print("BACKEND_CURVE_ANALYSIS_INSTALLED_OK")


def create_tests() -> None:
    test_path = BACKEND / "test_tripping_curve_engineering.py"
    test_code = r'''import json

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import analyze_tripping_curve

cases = [
    {
        "name": "IEC60898_C63_MAGNETIC_GUARANTEED",
        "payload": dict(
            breaker_curve_profile="iec60898_ac",
            breaker_curve="C",
            rated_current_a=63,
            fault_current_ka=0.70,
            design_fault_duration_s=0.10,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TRIP_GUARANTEED",
    },
    {
        "name": "IEC60898_B63_TOLERANCE_ZONE",
        "payload": dict(
            breaker_curve_profile="iec60898_ac",
            breaker_curve="B",
            rated_current_a=63,
            fault_current_ka=0.25,
            design_fault_duration_s=0.10,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TOLERANCE_ZONE",
    },
    {
        "name": "IEC60947_MA_HAS_NO_THERMAL_OVERLOAD",
        "payload": dict(
            breaker_curve_profile="iec60947_ma",
            breaker_curve="MA",
            rated_current_a=100,
            fault_current_ka=1.50,
            design_fault_duration_s=0.10,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TRIP_GUARANTEED",
        "thermal": False,
    },
    {
        "name": "HIGH_FAULT_REQUIRES_I2T",
        "payload": dict(
            breaker_curve_profile="iec60898_ac",
            breaker_curve="C",
            rated_current_a=32,
            fault_current_ka=10,
            design_fault_duration_s=0.01,
            current_type="AC",
        ),
        "expected_status": "MAGNETIC_TRIP_GUARANTEED",
        "duration_assessment": "USE_I2T_AND_CURRENT_LIMITING_DATA",
    },
]

report = []
for case in cases:
    result = analyze_tripping_curve(**case["payload"])
    checks = {
        "status": result["status"] == case["expected_status"],
    }
    if "thermal" in case:
        checks["thermal"] = result["thermal_overload_protection"] is case["thermal"]
    if "duration_assessment" in case:
        checks["duration_assessment"] = result["duration_assessment"] == case["duration_assessment"]
    report.append({"test": case["name"], "result": result, "checks": checks, "status": "PASS" if all(checks.values()) else "FAIL"})

print(json.dumps(report, indent=2, ensure_ascii=False))
if not all(item["status"] == "PASS" for item in report):
    raise SystemExit("TRIPPING_CURVE_ENGINEERING_TESTS_FAILED")
print("ALL_TRIPPING_CURVE_ENGINEERING_TESTS_PASS")
'''
    write(test_path, test_code)
    print("TRIPPING_CURVE_TESTS_CREATED_OK")


def main() -> None:
    pdf = find_reference_pdf()
    reference_target = ROOT / "docs" / "references" / "CA908024E_tripping_curves.pdf"
    reference_target.parent.mkdir(parents=True, exist_ok=True)
    if pdf.resolve() != reference_target.resolve():
        shutil.copy2(pdf, reference_target)
    extract_curve_assets(reference_target)
    component = detect_protection_component()
    rebuild_protection_component(component)
    patch_frontend_form()
    patch_schema()
    patch_engine()
    create_tests()
    print("PROTECTION_ENGINEERING_HIGH_LEVEL_INSTALL_OK")
    print("Backup:", backup_root)
    print("Protection component:", component)
    print("Reference PDF:", reference_target)


if __name__ == "__main__":
    main()
