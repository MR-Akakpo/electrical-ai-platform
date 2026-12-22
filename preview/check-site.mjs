// Opens the site in Chrome like a visitor: one calculation, one complete project and
// its PDF report. Without an address, serves and checks preview/dist.
// Usage: node preview/check-site.mjs [https://address-of-the-site/]
import { readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { extname } from "node:path";
import { chromium } from "playwright-core";

const TYPES = {
  ".css": "text/css", ".html": "text/html", ".js": "text/javascript", ".json": "application/json",
  ".mjs": "text/javascript", ".svg": "image/svg+xml", ".wasm": "application/wasm", ".woff2": "font/woff2",
};

function serveDist() {
  const server = createServer(async (request, response) => {
    const path = new URL(request.url, "http://localhost").pathname.replace(/\/$/, "/index.html");
    try {
      const body = await readFile(new URL(`./dist${path}`, import.meta.url));
      response.writeHead(200, { "Content-Type": TYPES[extname(path)] ?? "application/octet-stream" });
      response.end(body);
    } catch {
      response.writeHead(404).end();
    }
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () => resolve(server)));
}

const server = process.argv[2] ? null : await serveDist();
const site = process.argv[2] ?? `http://127.0.0.1:${server.address().port}/`;
const executablePath = process.env.CHROME_PATH;
const browser = await chromium.launch(executablePath ? { executablePath } : { channel: "chrome" });
try {
  const page = await browser.newPage();
  page.setDefaultTimeout(90_000);
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("response", (r) => r.status() >= 400 && errors.push(`${r.status()} ${r.url()}`));
  // The page prints for real; here, keep it in its printing state and let Chrome make the PDF.
  await page.addInitScript(() => {
    window.print = () => {
      window.printing = document.body.dataset.print;
    };
  });

  const opened = await page.goto(site);
  if (!opened.ok()) throw new Error(`${site} answered ${opened.status()}`);
  await page.locator(".hero-result .badge").waitFor();
  console.log(`home page: ${(await page.locator(".hero-result svg").first().textContent()).trim()}`);

  await page.goto(new URL("#project", site).href);
  const report = page.getByRole("button", { name: /Note de calcul du projet/ });
  await report.and(page.locator(":enabled")).click();
  await page.waitForFunction(() => window.printing);
  await page.evaluate(() => (document.body.dataset.print = window.printing));
  const pdf = await page.pdf({ preferCSSPageSize: true, printBackground: true });
  if (process.env.PDF_PATH) await writeFile(process.env.PDF_PATH, pdf);
  const pages = pdf.toString("latin1").match(/\/Type\s*\/Page\b/g)?.length ?? 0;
  if (pages < 2) throw new Error(`project report: ${pages} page(s), expected several`);
  console.log(`project report: ${pages} pages, ${Math.round(pdf.length / 1024)} kB`);
  if (errors.length) throw new Error(errors.join("\n"));
  console.log(`${site} works`);
} finally {
  await browser.close();
  server?.close();
}
