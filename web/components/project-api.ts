import type { Locale } from "@/i18n/messages";

import { payload, type ProjectResult, type ProjectState } from "./project-model";

/** Asks the engine for the whole project. `refused` is the API's answer when
 * the project cannot be calculated at all. */
export async function designProject(
  apiUrl: string,
  state: ProjectState,
  locale: Locale,
  signal?: AbortSignal,
): Promise<{ result: ProjectResult } | { refused: unknown; status: number }> {
  const response = await fetch(`${apiUrl}/projects/design`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload(state)),
    signal,
  });
  const data: unknown = await response.json();
  if (!response.ok) return { refused: data, status: response.status };
  const result = data as ProjectResult;
  for (const e of result.elements) {
    if (e.refused) e.refused = e.refused_translations?.[locale] ?? e.refused;
    if (e.arc_flash_refused) e.arc_flash_refused = e.arc_flash_refused_translations?.[locale] ?? e.arc_flash_refused;
  }
  return { result };
}
