/** Text of a specification, extracted in the browser: PDF, Word, Excel or plain
 * text. The assistant checks its reading against this same text. */

import { readXlsx, unzip } from "../load-import";

export class DocumentError extends Error {
  readonly reason: "scan" | "format";
  constructor(reason: "scan" | "format") {
    super(reason);
    this.reason = reason;
  }
}

async function pdfText(data: ArrayBuffer): Promise<string> {
  const pdfjs = await import("pdfjs-dist");
  pdfjs.GlobalWorkerOptions.workerPort ??= new Worker(new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url), { type: "module" });
  const pdf = await pdfjs.getDocument({ data }).promise;
  const pages: string[] = [];
  for (let n = 1; n <= pdf.numPages; n += 1) {
    const { items } = await (await pdf.getPage(n)).getTextContent();
    let page = "";
    let y: number | null = null;
    for (const item of items) {
      if (!("str" in item)) continue;
      // Cells of a table row are apart on the page but on the same height.
      const height = item.transform[5] as number;
      if (y !== null && Math.abs(height - y) > 2 && !page.endsWith("\n")) page += "\n";
      page += item.str + (item.hasEOL ? "\n" : "");
      if (item.str.trim()) y = height;
    }
    pages.push(page);
  }
  await pdf.loadingTask.destroy();
  const text = pages.join("\n\n");
  if (text.replace(/\s/g, "").length < 20 * pdf.numPages) throw new DocumentError("scan");
  return text;
}

async function docxText(data: ArrayBuffer): Promise<string> {
  const xml = (await unzip(data, (name) => name === "word/document.xml")).get("word/document.xml");
  if (!xml) throw new DocumentError("format");
  const W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
  const body = new DOMParser().parseFromString(xml, "application/xml");
  const paragraph = (p: Element) =>
    Array.from(p.getElementsByTagNameNS(W, "*"))
      .map((e) => (e.localName === "t" ? e.textContent : e.localName === "tab" ? "\t" : e.localName === "br" ? "\n" : ""))
      .join("");
  const lines: string[] = [];
  const visit = (node: Element) => {
    for (const child of Array.from(node.children)) {
      if (child.localName === "p") lines.push(paragraph(child));
      else if (child.localName === "tr")
        lines.push(
          Array.from(child.children)
            .filter((c) => c.localName === "tc")
            .map((c) => Array.from(c.getElementsByTagNameNS(W, "p")).map(paragraph).join(" "))
            .join("\t"),
        );
      else visit(child);
    }
  };
  visit(body.documentElement);
  return lines.join("\n");
}

export async function readDocument(file: File): Promise<string> {
  const name = file.name.toLowerCase();
  if (name.endsWith(".pdf")) return pdfText(await file.arrayBuffer());
  if (name.endsWith(".docx")) return docxText(await file.arrayBuffer());
  if (name.endsWith(".xlsx")) return (await readXlsx(await file.arrayBuffer())).map((row) => row.join("\t")).join("\n");
  if (/\.(txt|csv|md)$/.test(name)) return file.text();
  throw new DocumentError("format");
}
