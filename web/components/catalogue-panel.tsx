"use client";

import { useRef, useState } from "react";

import { fill, type ProjectText } from "@/i18n/project";

import { readCatalogue, templateCsv, type CatalogueEntry } from "./catalogue-import";
import { readTableFile } from "./load-import";

/** The engineer's catalogue of protective devices: imported from a
 * spreadsheet, kept with the project. For each device it sizes, the engine
 * picks a listed reference whose breaking capacity holds the fault level. */
export function CataloguePanel({
  catalogue,
  onChange,
  text,
}: {
  catalogue: CatalogueEntry[];
  onChange: (entries: CatalogueEntry[]) => void;
  text: ProjectText;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [report, setReport] = useState<string[]>([]);

  async function load(file: File) {
    try {
      const { rows, found } = readCatalogue(await readTableFile(file));
      if (!found) {
        setReport([text.catNoHeader]);
        return;
      }
      const entries = rows.flatMap((r) => (r.entry ? [r.entry] : []));
      const rejected = rows.filter((r) => !r.entry);
      onChange(entries);
      setReport([
        fill(text.catRead, { n: entries.length }),
        ...rejected.slice(0, 20).map((r) => fill(text.catRejected, { line: r.line, issues: r.issues.map((x) => text.catIssues[x] ?? x).join(", ") })),
      ]);
    } catch {
      setReport([text.catNoHeader]);
    }
  }

  function template() {
    const blob = new Blob(["\ufeff", templateCsv()], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "catalogue-protections.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  }

  const brands = [...new Set(catalogue.map((e) => e.manufacturer))];
  return (
    <details className="panel-block">
      <summary>
        {text.catTitle} : {catalogue.length ? fill(text.catCount, { n: catalogue.length }) : text.catEmpty}
      </summary>
      <p className="hint">{text.catHint}</p>
      {brands.length > 0 && <p className="hint">{brands.join(", ")}</p>}
      <div className="row">
        <button type="button" onClick={() => input.current?.click()}>
          {text.catImport}
        </button>
        <button type="button" onClick={template}>
          {text.catTemplate}
        </button>
        {catalogue.length > 0 && (
          <button type="button" onClick={() => (onChange([]), setReport([]))}>
            {text.catClear}
          </button>
        )}
        <input
          ref={input}
          type="file"
          accept=".csv,.txt,.xlsx"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void load(file);
            e.target.value = "";
          }}
        />
      </div>
      {report.length > 0 && (
        <ul className="muted" role="status">
          {report.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
    </details>
  );
}
