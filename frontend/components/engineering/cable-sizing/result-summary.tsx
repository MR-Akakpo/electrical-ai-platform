/*
 * H1.10ZZB_V1B_MULTICABLE_PER_CONDUCTOR_VISIBLE_SOLUTIONS
 * H1.10ZZ_V1_RESTORE_CANONICAL_SECTION_HELPER_SENTINEL
 * h110ztCanonicalSectionLabel: visible result values must remain sourced from h110zt_section_contract
 * first, then from the canonical selected_cable fallback only.
 */

"use client";

type UnknownRecord = Record<string, unknown>;

type ResultSummaryProps = {
  results?: unknown;
  result?: unknown;
  data?: unknown;
  studyScope?: unknown;
};

type SummaryValue = string | number | null;

type CableSummary = {
  section: number | null;
  parallel: number | null;
  ib: number | null;
  iz: number | null;
  voltageDrop: number | null;
  margin: number | null;
  composition: string | null;
  status: string | null;
  limiting: string | null;
};

type MulticableSolution = {
  parallel: number | null;
  section: number | null;
  equivalentSection: number | null;
  voltageDrop: number | null;
  iz: number | null;
  ib: number | null;
  composition: string | null;
  reviewRequired: boolean;
  statusLabel: string | null;
  perConductorLabel: string | null;
};

/* H1.10ZZD_V1_RESTORE_CANONICAL_K_FACTORS_VISIBLE_VALUES START - K factor data helpers */
type KFactorSummary = {
  letter: string | null;
  final: number | null;
  k1Pose: number | null;
  k2Grouping: number | null;
  k3AirTemp: number | null;
  k4Buried: number | null;
  k5BuriedGrouping: number | null;
  k6Soil: number | null;
  k7SoilTemp: number | null;
  knHarmonics: number | null;
  ksParallel: number | null;
  formula: string | null;
  hasAny: boolean;
};
/* H1.10ZZD_V1_RESTORE_CANONICAL_K_FACTORS_VISIBLE_VALUES END - K factor data helpers */

function asRecord(value: unknown): UnknownRecord {
  return value !== null && typeof value === "object" && !Array.isArray(value) ? (value as UnknownRecord) : {};
}

function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function toNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim() !== "") {
    const n = Number(value.replace(",", "."));
    return Number.isFinite(n) ? n : null;
  }
  return null;
}

function toText(value: unknown): string | null {
  return typeof value === "string" && value.trim() !== "" ? value.trim() : null;
}

function firstNumber(records: UnknownRecord[], keys: string[]): number | null {
  for (const record of records) {
    for (const key of keys) {
      const n = toNumber(record[key]);
      if (n !== null) {
        return n;
      }
    }
  }
  return null;
}

function firstText(records: UnknownRecord[], keys: string[]): string | null {
  for (const record of records) {
    for (const key of keys) {
      const text = toText(record[key]);
      if (text) {
        return text;
      }
    }
  }
  return null;
}

function formatNumber(value: SummaryValue, digits = 2): string {
  const n = typeof value === "number" ? value : toNumber(value);
  if (n === null) {
    return "-";
  }
  const rounded = Math.abs(n) >= 100 ? Number(n.toFixed(1)) : Number(n.toFixed(digits));
  return new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: digits,
    minimumFractionDigits: 0,
  }).format(rounded);
}

function getContractSource(source: UnknownRecord): UnknownRecord[] {
  const contract = asRecord(source.h110zt_section_contract ?? source.section_contract ?? source.canonical_section_contract);
  const selected = asRecord(source.selected_cable);
  const optimized = asRecord(source.optimized_cable);
  const optimizedSelected = asRecord(optimized.selected);
  const recommended = asRecord(source.recommended_solution ?? source.solution_recommandee ?? source.solution);
  return [contract, selected, optimizedSelected, optimized, recommended, source];
}

function getCableSummary(source: UnknownRecord): CableSummary {
  const sources = getContractSource(source);
  const section = firstNumber(sources, [
    "section_per_cable_mm2",
    "canonical_selected_section",
    "selected_section_mm2",
    "section_mm2",
    "cable_section_mm2",
  ]);
  const parallel = firstNumber(sources, ["parallel_cables", "parallel_count", "number_of_parallel_cables"]);
  const ib = firstNumber(sources, ["ib_a", "design_current_a", "required_current_with_margin_a", "required_current_a", "current_a"]);
  const iz = firstNumber(sources, ["iz_total_a", "corrected_ampacity_total_a", "corrected_ampacity_a", "ampacity_a", "iz_a"]);
  const voltageDrop = firstNumber(sources, ["voltage_drop_percent", "du_percent", "voltage_drop_pct"]);
  const margin = firstNumber(sources, ["thermal_margin_percent", "ampacity_margin_percent", "margin_percent"]);
  const composition = firstText(sources, ["composition_display", "cable_composition_display", "composition"]);
  const status = firstText(sources, ["status_label", "cable_status", "status", "conformity_status"]);
  const limiting = firstText(sources, ["limiting_constraint", "dimensioning_constraint", "constraint", "sizing_driver"]);
  return { section, parallel, ib, iz, voltageDrop, margin, composition, status, limiting };
}

function solutionFromUnknown(value: unknown): MulticableSolution | null {
  const item = asRecord(value);
  if (Object.keys(item).length === 0) {
    return null;
  }
  const parallel = firstNumber([item], ["parallel_cables_per_conductor", "parallel_cables", "parallel_count", "parallel"]);
  const section = firstNumber([item], ["section_per_cable_mm2", "section_mm2", "cable_section_mm2"]);
  if (parallel === null || parallel <= 1 || section === null || section <= 0) {
    return null;
  }
  const equivalentSection =
    firstNumber([item], ["equivalent_section_per_conductor_mm2", "total_equivalent_section_mm2", "equivalent_section_mm2"]) ??
    parallel * section;
  const voltageDrop = firstNumber([item], ["voltage_drop_percent", "du_percent", "voltage_drop_pct"]);
  const iz = firstNumber([item], ["iz_total_a", "iz_a", "corrected_ampacity_total_a", "corrected_ampacity_a", "ampacity_a"]);
  const ib = firstNumber([item], ["ib_a", "design_current_a", "required_current_a"]);
  const composition = firstText([item], ["display_label", "composition_display", "cable_composition_display", "composition"]);
  const statusLabel = firstText([item], ["status_label", "status", "selection_policy"]);
  const perConductorLabel = firstText([item], ["per_conductor_label", "conductor_label"]);
  const reviewRequired = Boolean(item.engineering_review_required ?? item.architecture_review_required ?? parallel >= 5);
  return { parallel, section, equivalentSection, voltageDrop, iz, ib, composition, reviewRequired, statusLabel, perConductorLabel };
}

function getMulticableSolutions(source: UnknownRecord): MulticableSolution[] {
  const candidates = [
    ...asArray(source.be_multicable_solutions),
    ...asArray(source.multicable_solutions),
    ...asArray(source.parallel_multicable_solutions),
    ...asArray(source.engineering_parallel_alternatives),
    ...asArray(source.be_parallel_alternatives),
    ...asArray(source.parallel_alternatives),
    ...asArray(source.h110zt_parallel_alternatives),
  ];
  const seen = new Set<string>();
  const solutions: MulticableSolution[] = [];
  for (const candidate of candidates) {
    const solution = solutionFromUnknown(candidate);
    if (!solution) {
      continue;
    }
    const key = `${solution.parallel}-${solution.section}-${solution.voltageDrop ?? ""}`;
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    solutions.push(solution);
  }
  return solutions.slice(0, 4);
}

/* H1.10ZZD_V1_RESTORE_CANONICAL_K_FACTORS_VISIBLE_VALUES START - canonical K extraction */
function nestedRecord(source: UnknownRecord, keys: string[]): UnknownRecord {
  for (const key of keys) {
    const value = asRecord(source[key]);
    if (Object.keys(value).length > 0) {
      return value;
    }
  }
  return {};
}

function kFirstNumber(records: UnknownRecord[], keys: string[]): number | null {
  return firstNumber(records, keys);
}

function kFirstText(records: UnknownRecord[], keys: string[]): string | null {
  return firstText(records, keys);
}

function formatKFactor(value: number | null): string {
  if (value === null) {
    return "Non applicable";
  }
  return formatNumber(value, 3);
}

function buildKFormula(k: KFactorSummary): string {
  const parts: string[] = [];
  if (k.k1Pose !== null) parts.push("K1");
  if (k.k2Grouping !== null) parts.push("K2");
  if (k.k3AirTemp !== null) parts.push("K3");
  if (k.k4Buried !== null) parts.push("K4");
  if (k.k5BuriedGrouping !== null) parts.push("K5");
  if (k.k6Soil !== null) parts.push("K6");
  if (k.k7SoilTemp !== null) parts.push("K7");
  if (k.knHarmonics !== null) parts.push("Kn");
  if (k.ksParallel !== null) parts.push("Ks");
  return parts.length > 0 ? `K = ${parts.join(" × ")}` : "Non précisée";
}

function getKFactorSummary(source: UnknownRecord): KFactorSummary {
  const contract = asRecord(source.h110zt_section_contract ?? source.section_contract ?? source.canonical_section_contract);
  const selected = asRecord(source.selected_cable);
  const optimized = asRecord(source.optimized_cable);
  const optimizedSelected = asRecord(optimized.selected);
  const correctionFactors = nestedRecord(source, [
    "correction_factors",
    "correctionFactors",
    "k_factors",
    "kFactors",
    "installation_correction_factors",
    "derating_factors",
    "ampacity_correction_factors",
  ]);
  const selectedCorrectionFactors = nestedRecord(selected, ["correction_factors", "k_factors", "derating_factors"]);
  const contractCorrectionFactors = nestedRecord(contract, ["correction_factors", "k_factors", "derating_factors"]);
  const records = [
    correctionFactors,
    contractCorrectionFactors,
    selectedCorrectionFactors,
    selected,
    optimizedSelected,
    optimized,
    contract,
    source,
  ];

  const letter = kFirstText(records, [
    "letter",
    "lettre",
    "selection_letter",
    "lettre_selection",
    "reference_method_letter",
    "installation_method_letter",
    "method_letter",
    "installation_reference_method",
  ]);
  const final = kFirstNumber(records, [
    "K_final",
    "k_final",
    "kFinal",
    "final_k",
    "global_k",
    "global_factor",
    "global_correction_factor",
    "correction_factor_global",
    "total_correction_factor",
    "overall_correction_factor",
    "derating_factor",
    "k_total",
    "K",
  ]);
  const k1Pose = kFirstNumber(records, ["K1", "k1", "K1_pose", "k1_pose", "pose_factor", "installation_factor", "method_factor"]);
  const k2Grouping = kFirstNumber(records, ["K2", "k2", "K2_grouping", "k2_grouping", "grouping_factor", "group_factor"]);
  const k3AirTemp = kFirstNumber(records, [
    "K3",
    "k3",
    "K3_temperature_air",
    "k3_temperature_air",
    "air_temperature_factor",
    "ambient_temperature_factor",
    "temperature_air_factor",
  ]);
  const k4Buried = kFirstNumber(records, ["K4", "k4", "K4_buried", "k4_buried", "buried_factor", "burial_factor"]);
  const k5BuriedGrouping = kFirstNumber(records, [
    "K5",
    "k5",
    "K5_buried_grouping",
    "k5_buried_grouping",
    "buried_grouping_factor",
    "underground_grouping_factor",
  ]);
  const k6Soil = kFirstNumber(records, ["K6", "k6", "K6_soil", "k6_soil", "soil_factor", "soil_thermal_resistivity_factor"]);
  const k7SoilTemp = kFirstNumber(records, [
    "K7",
    "k7",
    "K7_soil_temperature",
    "k7_soil_temperature",
    "soil_temperature_factor",
    "ground_temperature_factor",
  ]);
  const knHarmonics = kFirstNumber(records, [
    "Kn",
    "kn",
    "K_n",
    "k_n",
    "Kn_harmonics",
    "kn_harmonics",
    "harmonic_factor",
    "harmonics_factor",
    "neutral_harmonic_factor",
  ]);
  const ksParallel = kFirstNumber(records, [
    "Ks",
    "ks",
    "K_s",
    "k_s",
    "Ks_parallel",
    "ks_parallel",
    "parallel_factor",
    "parallel_cable_factor",
  ]);

  const base: KFactorSummary = {
    letter,
    final,
    k1Pose,
    k2Grouping,
    k3AirTemp,
    k4Buried,
    k5BuriedGrouping,
    k6Soil,
    k7SoilTemp,
    knHarmonics,
    ksParallel,
    formula: null,
    hasAny: false,
  };
  const formula =
    kFirstText(records, ["formula", "formule", "k_formula", "correction_formula", "global_formula"]) ??
    buildKFormula(base);
  const hasAny =
    letter !== null ||
    final !== null ||
    k1Pose !== null ||
    k2Grouping !== null ||
    k3AirTemp !== null ||
    k4Buried !== null ||
    k5BuriedGrouping !== null ||
    k6Soil !== null ||
    k7SoilTemp !== null ||
    knHarmonics !== null ||
    ksParallel !== null;
  return { ...base, formula, hasAny };
}

function KFactorLine({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm">
      <span className="font-semibold text-slate-700">{label}</span>
      <span className="font-bold text-slate-950">{value}</span>
    </div>
  );
}
/* H1.10ZZD_V1_RESTORE_CANONICAL_K_FACTORS_VISIBLE_VALUES END - canonical K extraction */

function SummaryCard({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">{label}</div>
      <div className="mt-2 text-lg font-bold text-slate-900">{value}</div>
      {hint ? <div className="mt-1 text-xs text-slate-500">{hint}</div> : null}
    </div>
  );
}

function StatusPill({ reviewRequired }: { reviewRequired: boolean }) {
  return (
    <span className="inline-flex rounded-full border border-slate-200 px-2.5 py-1 text-xs font-semibold text-slate-700">
      {reviewRequired ? "Revue architecture BE requise" : "Alternative BE à valider"}
    </span>
  );
}

export function ResultSummary({ results, result, data }: ResultSummaryProps) {
  const source = asRecord(results ?? result ?? data);
  const summary = getCableSummary(source);
  const alternatives = getMulticableSolutions(source);
  const kFactors = getKFactorSummary(source);

  if (Object.keys(source).length === 0) {
    return null;
  }

  const selectedComposition =
    summary.composition ?? `${formatNumber(summary.parallel ?? 1, 0)} circuit : section ${formatNumber(summary.section)} mm² par câble`;

  /* H1.10ZZP_V1_PLATFORM_DU_LIMIT_NEUTRAL_POLICY START */
  const h110zzpPolicySources = [
    source,
    asRecord(source.h110zt_section_contract),
    asRecord(source.section_contract),
    asRecord(source.canonical_section_contract),
    asRecord(source.selected_cable),
    asRecord(source.optimized_cable),
    asRecord(asRecord(source.optimized_cable).selected),
    asRecord(source.neutral_composition_policy),
  ];
  const h110zzpVoltageDropLimit = firstNumber(h110zzpPolicySources, [
    "voltage_drop_limit_percent",
    "max_voltage_drop_percent",
    "allowed_voltage_drop_percent",
    "du_limit_percent",
    "max_du_percent",
  ]);
  const h110zzpVoltageDropLabel = h110zzpVoltageDropLimit !== null
    ? `${formatNumber(summary.voltageDrop)} % / limite ${formatNumber(h110zzpVoltageDropLimit)} %`
    : `${formatNumber(summary.voltageDrop)} %`;
  const h110zzpNeutralPolicyLabel = firstText(h110zzpPolicySources, [
    "neutral_policy_label",
    "display_label",
    "label_fr",
    "neutral_composition_label",
  ]);
  /* H1.10ZZP_V1_PLATFORM_DU_LIMIT_NEUTRAL_POLICY END */


  return (
    <section className="space-y-5 rounded-3xl border border-slate-200 bg-slate-50 p-5">
      <div>
        <div className="text-xs font-bold uppercase tracking-[0.18em] text-slate-500">Résultats du dimensionnement câble</div>
        <h2 className="mt-1 text-xl font-bold text-slate-950">Synthèse technique</h2>
        <p className="mt-1 max-w-3xl text-sm text-slate-600">
          Synthèse des résultats principaux : courant retenu, section par câble, capacité corrigée,
          chute de tension et statut de conformité.
        </p>
      </div>

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        <SummaryCard label="Solution recommandée" value={selectedComposition} />
        <SummaryCard label="Ib retenu" value={`${formatNumber(summary.ib)} A`} />
        <SummaryCard label="Iz corrigé total" value={`${formatNumber(summary.iz)} A`} />
        <SummaryCard label="Section par câble" value={`${formatNumber(summary.section)} mm²`} />
        <SummaryCard label="Nombre de parallèles" value={formatNumber(summary.parallel ?? 1, 0)} />
        <SummaryCard label="Chute de tension" value={h110zzpVoltageDropLabel} />
        <SummaryCard label="Marge thermique" value={`${formatNumber(summary.margin)} %`} />
        <SummaryCard label="Statut" value={summary.status ?? "À vérifier"} />
        {h110zzpNeutralPolicyLabel ? <SummaryCard label="Traitement neutre" value={h110zzpNeutralPolicyLabel} /> : null}
        <SummaryCard label="Contrainte dimensionnante" value={summary.limiting ?? "Non précisée"} />
      </div>


      {/* H1.10ZZD_V1_RESTORE_CANONICAL_K_FACTORS_VISIBLE_VALUES START - visible canonical K factors */}
      {kFactors.hasAny ? (
        <div className="rounded-2xl border border-blue-100 bg-blue-50 p-4 shadow-sm">
          <div className="text-xs font-bold uppercase tracking-[0.14em] text-slate-600">Facteurs de correction K calculés</div>
          <div className="mt-4 grid gap-3 md:grid-cols-2">
            <KFactorLine label="Lettre" value={kFactors.letter ?? "Non précisée"} />
            <KFactorLine label="K final" value={formatKFactor(kFactors.final)} />
            <KFactorLine label="K1 pose" value={formatKFactor(kFactors.k1Pose)} />
            <KFactorLine label="K2 groupement" value={formatKFactor(kFactors.k2Grouping)} />
            <KFactorLine label="K3 température air" value={formatKFactor(kFactors.k3AirTemp)} />
            <KFactorLine label="K4 enterré" value={formatKFactor(kFactors.k4Buried)} />
            <KFactorLine label="K5 groupement enterré" value={formatKFactor(kFactors.k5BuriedGrouping)} />
            <KFactorLine label="K6 sol" value={formatKFactor(kFactors.k6Soil)} />
            <KFactorLine label="K7 température sol" value={formatKFactor(kFactors.k7SoilTemp)} />
            <KFactorLine label="Kn harmoniques" value={formatKFactor(kFactors.knHarmonics)} />
            <KFactorLine label="Ks parallèles" value={formatKFactor(kFactors.ksParallel)} />
            <KFactorLine label="Formule" value={kFactors.formula ?? "Non précisée"} />
          </div>
        </div>
      ) : null}
      {/* H1.10ZZD_V1_RESTORE_CANONICAL_K_FACTORS_VISIBLE_VALUES END - visible canonical K factors */}

      {alternatives.length > 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="text-xs font-bold uppercase tracking-[0.14em] text-slate-500">
            Solutions multi-câbles par conducteur
          </div>
          <div className="mt-1 text-sm text-slate-600">
            Alternatives proposées pour analyse d’ingénierie ; aucune architecture parallèle n’est sélectionnée automatiquement.
          </div>
          <div className="mt-4 space-y-3">
            {alternatives.map((alternative, index) => {
              const label = alternative.perConductorLabel ?? "conducteur";
              const title =
                alternative.composition ??
                `${formatNumber(alternative.parallel, 0)} câbles en parallèle par ${label} · ${formatNumber(alternative.section)} mm² par câble`;
              return (
                <div key={`${alternative.parallel}-${alternative.section}-${index}`} className="rounded-xl border border-slate-200 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-semibold text-slate-900">{title}</div>
                    <StatusPill reviewRequired={alternative.reviewRequired} />
                  </div>
                  <div className="mt-3 grid gap-2 text-sm text-slate-700 md:grid-cols-4">
                    <div>
                      <span className="font-semibold">Parallèles : </span>
                      {formatNumber(alternative.parallel, 0)} par {label}
                    </div>
                    <div>
                      <span className="font-semibold">Section unitaire : </span>
                      {formatNumber(alternative.section)} mm²
                    </div>
                    <div>
                      <span className="font-semibold">Section équivalente : </span>
                      {formatNumber(alternative.equivalentSection)} mm²
                    </div>
                    <div>
                      <span className="font-semibold">Iz total : </span>
                      {formatNumber(alternative.iz)} A
                    </div>
                    <div>
                      <span className="font-semibold">Ib : </span>
                      {formatNumber(alternative.ib)} A
                    </div>
                    <div>
                      <span className="font-semibold">ΔU : </span>
                      {formatNumber(alternative.voltageDrop)} %
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : null}
    </section>
  );
}

export default ResultSummary;
