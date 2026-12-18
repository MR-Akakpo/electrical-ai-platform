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
  },
};

export function isLocale(value: string | null): value is Locale {
  return value !== null && (locales as readonly string[]).includes(value);
}
