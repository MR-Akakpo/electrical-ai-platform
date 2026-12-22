/** The complete study file in one archive: calculation note (HTML, ready to
 * print to PDF), single-line diagram (DXF), cable schedule, cable quantities,
 * list of protective devices with their references, the project file (to
 * reopen or compare a later revision) and a summary of what remains to check.
 * Everything is built from the current results: nothing is recomputed here. */

import type { ElementResult, ProjectResult, ProjectState } from "./project-model";
import { devicesCsv } from "./device-list";
import { zip, type ZipEntry } from "./zip";

/** The platform's name, as the archive and the note credit it. */
export const PRODUCT = "VOLTANOUR";

export type DossierText = {
  files: Record<"note" | "diagram" | "schedule" | "quantities" | "devices" | "readme" | "archive", string>;
  devicesHeader: string[];
  devicesSummaryHeader: string[];
  readme: {
    title: string;
    contents: string;
    describe: Record<"note" | "diagram" | "schedule" | "quantities" | "devices" | "project", string>;
    status: string;
    compliant: string;
    notCompliant: string;
    unchecked: string;
    revision: string;
    date: string;
    sources: string;
    elements: string;
    madeWith: string;
  };
  mcb: string;
  adjustable: string;
};

/** The calculation note as a standalone page: the rendered report with the
 * site's style sheets inlined, shown on screen (not only when printing). */
export function reportHtml(title: string, lang: string): string | null {
  const report = document.querySelector(".project-report");
  if (!report) return null;
  const css: string[] = [];
  for (const sheet of Array.from(document.styleSheets)) {
    try {
      css.push(Array.from(sheet.cssRules, (r) => r.cssText).join("\n"));
    } catch {
      // A style sheet from another origin cannot be read: the note keeps its structure.
    }
  }
  const body = report.outerHTML.replace(' aria-hidden="true"', "");
  const escape = (s: string) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c] ?? c);
  return `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="generator" content="${PRODUCT}">
<title>${escape(title)}</title>
<style>
${css.join("\n")}
body { background: #fff; margin: 0; }
.project-report { display: block !important; max-width: 200mm; margin: 0 auto; padding: 10mm; }
@page { size: A4; margin: 12mm; }
@media print { .project-report { padding: 0; } }
</style>
</head>
<body>
${body}
</body>
</html>
`;
}

function readme(
  state: ProjectState,
  result: ProjectResult,
  t: DossierText,
  names: Record<keyof DossierText["readme"]["describe"], string>,
  revision: string | null,
  locale: string,
): string {
  const r = t.readme;
  const failing = result.elements.filter((e: ElementResult) => !e.compliant).map((e) => e.name);
  const unchecked = new Set(result.elements.flatMap((e) => e.unchecked)).size;
  const date = new Intl.DateTimeFormat(locale, { dateStyle: "long" }).format(new Date());
  const lines = [
    r.title,
    `${r.madeWith} ${PRODUCT}`,
    "",
    `${r.date} : ${date}`,
    ...(revision ? [`${r.revision} : ${revision}`] : []),
    "",
    r.contents,
    ...(Object.keys(names) as (keyof typeof names)[]).map((k) => `- ${names[k]} : ${r.describe[k]}`),
    "",
    r.status,
    result.compliant ? `- ${r.compliant}` : `- ${r.notCompliant} ${failing.join(", ")}`,
    `- ${r.unchecked} ${unchecked}`,
    `- ${r.sources} ${result.sources.length}`,
    `- ${state.items.length} ${r.elements}`,
  ];
  return lines.join("\r\n");
}

export type DossierParts = {
  state: ProjectState;
  result: ProjectResult;
  base: string; // file name prefix
  locale: string;
  revision: string | null;
  projectJson: string;
  scheduleCsv: string;
  quantitiesCsv: string;
  dxf: string;
  noteHtml: string | null;
};

export function buildDossier(p: DossierParts, t: DossierText): Uint8Array {
  const f = t.files;
  const name = (n: string) => `${p.base}-${n}`;
  const names = {
    note: name(f.note),
    diagram: name(f.diagram),
    schedule: name(f.schedule),
    quantities: name(f.quantities),
    devices: name(f.devices),
    project: `${p.base}.json`, // the same name as a saved project
  };
  const entries: ZipEntry[] = [
    { name: f.readme, content: readme(p.state, p.result, t, names, p.revision, p.locale) },
    ...(p.noteHtml ? [{ name: names.note, content: p.noteHtml }] : []),
    { name: names.diagram, content: p.dxf },
    { name: names.schedule, content: p.scheduleCsv },
    { name: names.quantities, content: p.quantitiesCsv },
    { name: names.devices, content: devicesCsv(p.state, p.result, p.locale, t) },
    { name: names.project, content: p.projectJson },
  ];
  return zip(entries);
}
