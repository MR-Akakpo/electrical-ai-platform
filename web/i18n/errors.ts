import type { Locale } from "@/i18n/messages";

type Issue = { type?: string; loc?: (string | number)[]; msg?: string; ctx?: Record<string, unknown> };
type Text = readonly [fr: string, en: string, es: string];

const INDEX = { fr: 0, en: 1, es: 2 } as const;

/** Reasons given by the API's form check (Pydantic error types). {x} is the limit. */
const REASONS: Record<string, Text> = {
  missing: ["valeur à renseigner", "value required", "valor obligatorio"],
  greater_than: ["doit être supérieur à {x}", "must be above {x}", "debe ser mayor que {x}"],
  greater_than_equal: ["doit être au moins égal à {x}", "must be at least {x}", "debe ser como mínimo {x}"],
  less_than: ["doit être inférieur à {x}", "must be below {x}", "debe ser menor que {x}"],
  less_than_equal: ["ne doit pas dépasser {x}", "must not exceed {x}", "no debe superar {x}"],
  number: ["nombre attendu", "number expected", "se espera un número"],
  whole: ["nombre entier attendu", "whole number expected", "se espera un número entero"],
  choice: ["choix non prévu", "not one of the choices", "opción no prevista"],
  other: ["valeur refusée", "value refused", "valor rechazado"],
};
const ALIASES: Record<string, string> = {
  float_type: "number",
  float_parsing: "number",
  finite_number: "number",
  int_type: "whole",
  int_parsing: "whole",
  int_from_float: "whole",
  literal_error: "choice",
  enum: "choice",
};

function reason(issue: Issue, locale: Locale): string {
  const type = issue.type ?? "";
  const text = (REASONS[type] ?? REASONS[ALIASES[type] ?? "other"])[INDEX[locale]];
  const limit = Object.values(issue.ctx ?? {}).find((v) => typeof v === "number");
  return text.replace("{x}", limit === undefined ? "" : new Intl.NumberFormat(locale).format(limit as number));
}

/** What the API refused and why, in the user's language. null: the answer gives no reason.
 * `label` names a field from its path in the form. */
export function refusal(answer: unknown, locale: Locale, label: (path: (string | number)[]) => string): string | null {
  const { detail, translations } = (answer ?? {}) as { detail?: unknown; translations?: Partial<Record<Locale, string>> };
  if (typeof detail === "string") return translations?.[locale] ?? detail;
  if (!Array.isArray(detail) || detail.length === 0) return null;
  return (detail as Issue[]).map((d) => `${label((d.loc ?? []).slice(1))} : ${reason(d, locale)}`.replace(" :", locale === "fr" ? "\u00a0:" : ":")).join(" ; ");
}
