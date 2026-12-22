export const locales = ["fr", "en", "es"] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = "fr";

export type Messages = {
  languageName: string;
  title: string;
  tagline: string;
  standardsTitle: string;
  standardsIntro: string;
  extends: string;
  frequency: string;
  units: string;
  dataStatus: Record<string, string>;
  unitSystem: Record<string, string>;
  tablesVerified: string;
  tablesProvisional: string;
  loading: string;
  apiUnavailable: string;
  principleTitle: string;
  principle: string;
  language: string;
  report: {
    title: string;
    kicker: string;
    project: string;
    reference: string;
    author: string;
    date: string;
    print: string;
    inputs: string;
    results: string;
    quantity: string;
    value: string;
    refs: string;
    sources: string;
    disclaimer: string;
  };
  calculators: {
    title: string;
    intro: string;
    choose: string;
    search: string;
    none: string;
    optional: string;
    run: string;
    running: string;
    result: string;
    details: string;
    formula: string;
    sources: string;
    yes: string;
    no: string;
    invalid: string;
    refused: string;
    missing: string;
    failed: string;
  };
  circuit: {
    title: string;
    intro: string;
    name: string;
    defaultName: string;
    design: string;
    rated: string;
    device: string;
    breaker: string;
    fuse: string;
    method: string;
    material: string;
    copper: string;
    aluminium: string;
    insulation: string;
    loaded: string;
    length: string;
    voltage: string;
    system: string;
    threePhase: string;
    singlePhase: string;
    supply: string;
    supplyPublic: string;
    supplyPrivate: string;
    use: string;
    lighting: string;
    otherUses: string;
    upstream: string;
    trip: string;
    pe: string;
    energy: string;
    compute: string;
    refused: string;
    invalid: string;
    compliant: string;
    notCompliant: string;
    check: string;
    value: string;
    requirement: string;
    result: string;
    ok: string;
    ko: string;
    download: string;
    checks: Record<string, string>;
  };
};

export const messages: Record<Locale, Messages> = {
  fr: {
    languageName: "Français",
    title: "Plateforme ouverte de calcul électrique",
    tagline:
      "Un cœur IEC, des normes nationales à brancher, et des résultats qui citent toujours leur source.",
    standardsTitle: "Normes disponibles",
    standardsIntro: "Chaque projet choisit sa norme. Les modules nationaux s'appuient sur le cœur IEC.",
    extends: "S'appuie sur",
    frequency: "Fréquence par défaut",
    units: "Unités par défaut",
    dataStatus: {
      not_loaded: "Aucune table vérifiée",
      partial: "Données partielles",
      verified: "Tables vérifiées",
    },
    unitSystem: { metric: "métriques", imperial: "impériales" },
    tablesVerified: "{verified} / {required} tables normatives vérifiées",
    tablesProvisional: "{count} tables provisoires : calculées et recoupées, en attente de la norme officielle",
    loading: "Chargement…",
    apiUnavailable: "L'API ne répond pas. Vérifiez qu'elle est démarrée.",
    principleTitle: "Principe",
    principle:
      "Aucune valeur n'est utilisée sans sa référence normative et une double vérification. Sans donnée vérifiée, le calcul refuse de conclure.",
    language: "Langue",
    report: {
      title: "Note de calcul",
      kicker: "Note de calcul",
      project: "Affaire",
      reference: "Référence",
      author: "Rédigé par",
      date: "Date",
      print: "Imprimer ou enregistrer en PDF",
      inputs: "Données d'entrée",
      results: "Résultats",
      quantity: "Grandeur",
      value: "Valeur",
      refs: "Réf.",
      sources: "Références",
      disclaimer: "Calcul établi avec la Plateforme ouverte de calcul électrique. Les valeurs normatives sont calculées ou recoupées entre au moins deux sources gratuites indépendantes, et restent provisoires tant qu'elles n'ont pas été comparées au texte officiel de la norme. Le concepteur reste responsable de la vérification de l'installation.",
    },
    calculators: {
      title: "Calculateurs",
      intro: "Chaque calcul affiche sa formule, ses données et ses sources. Une donnée non confirmée par au moins deux sources est refusée, jamais estimée.",
      choose: "Calcul",
      search: "Chercher un calcul",
      none: "Aucun calcul ne correspond.",
      optional: "facultatif",
      run: "Calculer",
      running: "Calcul…",
      result: "Résultat",
      details: "Formule, données et sources",
      formula: "Formule :",
      sources: "Sources",
      yes: "Oui",
      no: "Non",
      invalid: "Données d'entrée invalides.",
      refused: "Refusé : donnée non confirmée par deux sources.",
      missing: "Donnée normative absente.",
      failed: "Échec du calcul.",
    },
    circuit: {
      title: "Note de calcul d'un circuit",
      intro:
        "Section, chute de tension, contrainte thermique et protection des personnes (TN), avec les sources de chaque valeur. Laissez vides les vérifications optionnelles.",
      name: "Nom du circuit",
      defaultName: "Circuit",
      design: "Courant d'emploi IB",
      rated: "Calibre In",
      device: "Protection",
      breaker: "Disjoncteur",
      fuse: "Fusible gG",
      method: "Mode de pose",
      material: "Âme",
      copper: "Cuivre",
      aluminium: "Aluminium",
      insulation: "Isolant",
      loaded: "Conducteurs chargés",
      length: "Longueur",
      voltage: "Tension nominale",
      system: "Réseau",
      threePhase: "Triphasé",
      singlePhase: "Monophasé",
      supply: "Alimentation",
      supplyPublic: "A : réseau public BT",
      supplyPrivate: "B : poste privé",
      use: "Usage",
      lighting: "Éclairage",
      otherUses: "Autres usages",
      upstream: "Chute de tension amont",
      trip: "Courant de déclenchement Ia (TN)",
      pe: "Section du PE",
      energy: "I²t de la protection",
      compute: "Calculer",
      refused: "Calcul refusé :",
      invalid: "données invalides.",
      compliant: "Conforme",
      notCompliant: "Non conforme",
      check: "Vérification",
      value: "Valeur",
      requirement: "Exigence",
      result: "Résultat",
      ok: "conforme",
      ko: "non conforme",
      download: "Télécharger la note (.md)",
      checks: {
        ib_le_in: "Courant d'emploi et calibre",
        section: "Section (courant admissible)",
        voltage_drop: "Chute de tension",
        thermal_withstand: "Contrainte thermique en court-circuit",
        tn_length: "Protection des personnes (TN)",
      },
    },
  },
  en: {
    languageName: "English",
    title: "Open electrical design platform",
    tagline: "An IEC core, pluggable national standards, and results that always cite their source.",
    standardsTitle: "Available standards",
    standardsIntro: "Each project picks its standard. National modules build on the IEC core.",
    extends: "Builds on",
    frequency: "Default frequency",
    units: "Default units",
    dataStatus: {
      not_loaded: "No verified table yet",
      partial: "Partial data",
      verified: "Tables verified",
    },
    unitSystem: { metric: "metric", imperial: "imperial" },
    tablesVerified: "{verified} / {required} normative tables verified",
    tablesProvisional: "{count} provisional tables: computed and cross-checked, pending the official standard",
    loading: "Loading…",
    apiUnavailable: "The API is not responding. Check that it is running.",
    principleTitle: "Principle",
    principle:
      "No value is used without its normative reference and a second check. Without verified data, a calculation refuses to conclude.",
    language: "Language",
    report: {
      title: "Calculation report",
      kicker: "Calculation report",
      project: "Project",
      reference: "Reference",
      author: "Prepared by",
      date: "Date",
      print: "Print or save as PDF",
      inputs: "Inputs",
      results: "Results",
      quantity: "Quantity",
      value: "Value",
      refs: "Ref.",
      sources: "References",
      disclaimer: "Calculated with the Open Electrical Calculation Platform. Normative values are computed or cross-checked between at least two independent free sources and remain provisional until compared with the official text of the standard. The designer remains responsible for verifying the installation.",
    },
    calculators: {
      title: "Calculators",
      intro: "Every calculation shows its formula, inputs and sources. A value that two sources do not confirm is refused, never estimated.",
      choose: "Calculation",
      search: "Find a calculation",
      none: "No calculation matches.",
      optional: "optional",
      run: "Calculate",
      running: "Calculating…",
      result: "Result",
      details: "Formula, inputs and sources",
      formula: "Formula:",
      sources: "Sources",
      yes: "Yes",
      no: "No",
      invalid: "Invalid input.",
      refused: "Refused: value not confirmed by two sources.",
      missing: "Normative data missing.",
      failed: "Calculation failed.",
    },
    circuit: {
      title: "Circuit calculation note",
      intro:
        "Cross-section, voltage drop, thermal withstand and fault protection (TN), with the source of every value. Leave optional checks empty.",
      name: "Circuit name",
      defaultName: "Circuit",
      design: "Design current IB",
      rated: "Rating In",
      device: "Protection",
      breaker: "Circuit-breaker",
      fuse: "gG fuse",
      method: "Installation method",
      material: "Conductor",
      copper: "Copper",
      aluminium: "Aluminium",
      insulation: "Insulation",
      loaded: "Loaded conductors",
      length: "Length",
      voltage: "Nominal voltage",
      system: "System",
      threePhase: "Three-phase",
      singlePhase: "Single-phase",
      supply: "Supply",
      supplyPublic: "A: public LV network",
      supplyPrivate: "B: private substation",
      use: "Use",
      lighting: "Lighting",
      otherUses: "Other uses",
      upstream: "Upstream voltage drop",
      trip: "Trip current Ia (TN)",
      pe: "PE cross-section",
      energy: "Device I²t",
      compute: "Calculate",
      refused: "Calculation refused:",
      invalid: "invalid data.",
      compliant: "Compliant",
      notCompliant: "Not compliant",
      check: "Check",
      value: "Value",
      requirement: "Requirement",
      result: "Result",
      ok: "compliant",
      ko: "not compliant",
      download: "Download the note (.md)",
      checks: {
        ib_le_in: "Design current and rating",
        section: "Cross-section (current-carrying capacity)",
        voltage_drop: "Voltage drop",
        thermal_withstand: "Short-circuit thermal withstand",
        tn_length: "Fault protection (TN)",
      },
    },
  },
  es: {
    languageName: "Español",
    title: "Plataforma abierta de cálculo eléctrico",
    tagline:
      "Un núcleo IEC, normas nacionales conectables y resultados que siempre citan su fuente.",
    standardsTitle: "Normas disponibles",
    standardsIntro: "Cada proyecto elige su norma. Los módulos nacionales se apoyan en el núcleo IEC.",
    extends: "Se apoya en",
    frequency: "Frecuencia por defecto",
    units: "Unidades por defecto",
    dataStatus: {
      not_loaded: "Ninguna tabla verificada",
      partial: "Datos parciales",
      verified: "Tablas verificadas",
    },
    unitSystem: { metric: "métricas", imperial: "imperiales" },
    tablesVerified: "{verified} / {required} tablas normativas verificadas",
    tablesProvisional: "{count} tablas provisionales: calculadas y contrastadas, pendientes de la norma oficial",
    loading: "Cargando…",
    apiUnavailable: "La API no responde. Compruebe que está en marcha.",
    principleTitle: "Principio",
    principle:
      "Ningún valor se usa sin su referencia normativa y una doble verificación. Sin datos verificados, el cálculo se niega a concluir.",
    language: "Idioma",
    report: {
      title: "Memoria de cálculo",
      kicker: "Memoria de cálculo",
      project: "Proyecto",
      reference: "Referencia",
      author: "Elaborado por",
      date: "Fecha",
      print: "Imprimir o guardar en PDF",
      inputs: "Datos de entrada",
      results: "Resultados",
      quantity: "Magnitud",
      value: "Valor",
      refs: "Ref.",
      sources: "Referencias",
      disclaimer: "Cálculo realizado con la Plataforma abierta de cálculo eléctrico. Los valores normativos se calculan o contrastan entre al menos dos fuentes gratuitas independientes y siguen siendo provisionales hasta compararlos con el texto oficial de la norma. El proyectista sigue siendo responsable de verificar la instalación.",
    },
    calculators: {
      title: "Calculadoras",
      intro: "Cada cálculo muestra su fórmula, sus datos y sus fuentes. Un valor no confirmado por dos fuentes se rechaza, nunca se estima.",
      choose: "Cálculo",
      search: "Buscar un cálculo",
      none: "Ningún cálculo coincide.",
      optional: "opcional",
      run: "Calcular",
      running: "Calculando…",
      result: "Resultado",
      details: "Fórmula, datos y fuentes",
      formula: "Fórmula:",
      sources: "Fuentes",
      yes: "Sí",
      no: "No",
      invalid: "Datos de entrada no válidos.",
      refused: "Rechazado: valor no confirmado por dos fuentes.",
      missing: "Falta un dato normativo.",
      failed: "El cálculo falló.",
    },
    circuit: {
      title: "Nota de cálculo de un circuito",
      intro:
        "Sección, caída de tensión, esfuerzo térmico y protección de las personas (TN), con la fuente de cada valor. Deje vacías las verificaciones opcionales.",
      name: "Nombre del circuito",
      defaultName: "Circuito",
      design: "Corriente de empleo IB",
      rated: "Calibre In",
      device: "Protección",
      breaker: "Interruptor automático",
      fuse: "Fusible gG",
      method: "Método de instalación",
      material: "Conductor",
      copper: "Cobre",
      aluminium: "Aluminio",
      insulation: "Aislamiento",
      loaded: "Conductores cargados",
      length: "Longitud",
      voltage: "Tensión nominal",
      system: "Red",
      threePhase: "Trifásica",
      singlePhase: "Monofásica",
      supply: "Alimentación",
      supplyPublic: "A: red pública BT",
      supplyPrivate: "B: centro de transformación propio",
      use: "Uso",
      lighting: "Alumbrado",
      otherUses: "Otros usos",
      upstream: "Caída de tensión aguas arriba",
      trip: "Corriente de disparo Ia (TN)",
      pe: "Sección del PE",
      energy: "I²t de la protección",
      compute: "Calcular",
      refused: "Cálculo rechazado:",
      invalid: "datos no válidos.",
      compliant: "Conforme",
      notCompliant: "No conforme",
      check: "Verificación",
      value: "Valor",
      requirement: "Exigencia",
      result: "Resultado",
      ok: "conforme",
      ko: "no conforme",
      download: "Descargar la nota (.md)",
      checks: {
        ib_le_in: "Corriente de empleo y calibre",
        section: "Sección (corriente admisible)",
        voltage_drop: "Caída de tensión",
        thermal_withstand: "Esfuerzo térmico en cortocircuito",
        tn_length: "Protección de las personas (TN)",
      },
    },
  },
};

export function isLocale(value: string | null): value is Locale {
  return value !== null && (locales as readonly string[]).includes(value);
}
